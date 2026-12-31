"""Comando `censo-setores`: filtra os arquivos de data/raw e grava em data/processed."""

import argparse
import sys
from pathlib import Path

import pandas as pd

from . import config, web
from .indicadores import calcular
from .malha import ler_malha
from .tabelas import SETOR, ler_tabela
from .xlsx import ler_dicionario


def processar(codigo: str, raw: Path, processed: Path) -> Path:
    destino = processed / codigo
    caminho_malha = config.encontrar(config.MALHA, raw)
    tabelas = {t: p for t, padrao in config.TEMAS.items() if (p := config.encontrar(padrao, raw))}
    if not caminho_malha and not tabelas:
        raise FileNotFoundError(f"Nenhum arquivo do IBGE em {raw}. Veja a lista no README.")
    destino.mkdir(parents=True, exist_ok=True)

    juntas = malha = None
    lidas = {}
    if caminho_malha:
        malha = ler_malha(caminho_malha, codigo)
        malha.to_file(destino / "malha.geojson", driver="GeoJSON")
        print(f"malha: {len(malha)} setores")
        # A malha já traz as variáveis básicas, como o total de moradores (V0001).
        juntas = pd.DataFrame(malha.drop(columns=malha.geometry.name))
    else:
        print("malha: arquivo não encontrado, pulando")

    for tema in config.TEMAS:
        if tema not in tabelas:
            print(f"{tema}: arquivo não encontrado, pulando")
            continue
        df = ler_tabela(tabelas[tema], codigo)
        lidas[tema] = df
        df.to_csv(destino / f"{tema}.csv", index=False)
        print(f"{tema}: {len(df)} setores, {len(df.columns) - 1} variáveis")
        if juntas is None:
            juntas = df
        else:
            novas = df.columns.difference(juntas.columns).tolist()
            juntas = juntas.merge(df[[SETOR, *novas]], on=SETOR, how="outer", validate="1:1")

    descricoes, dicionario = {}, None
    for caminho in sorted(raw.glob(config.DICIONARIOS)):
        descricoes |= ler_dicionario(caminho)
    if descricoes:
        dicionario = pd.DataFrame(sorted(descricoes.items()), columns=["variavel", "descricao"])
        dicionario.to_csv(destino / "dicionario.csv", index=False)
        print(f"dicionario: {len(dicionario)} variáveis com descrição")

    indicadores = calcular(juntas)
    indicadores.to_csv(destino / "indicadores.csv", index=False)
    print(f"indicadores: {len(indicadores.columns) - 1} colunas")

    if malha is None:
        print("mapa: sem a malha, os arquivos do site não foram gerados")
    else:
        n = web.gravar(destino, malha, lidas, juntas, dicionario)
        print(f"mapa: arquivos comprimidos de {n} município(s)")
    return destino


def main() -> None:
    p = argparse.ArgumentParser(prog="censo-setores", description=__doc__)
    p.add_argument(
        "--codigo",
        default=config.RIO_DE_JANEIRO,
        help="código IBGE do município (7 dígitos) ou da UF (2 dígitos). Padrão: %(default)s, estado do RJ",
    )
    p.add_argument("--raw", type=Path, default=config.RAW, help="pasta dos .zip do IBGE")
    p.add_argument("--processed", type=Path, default=config.PROCESSED, help="pasta de saída")
    a = p.parse_args()
    if not (a.codigo.isdigit() and len(a.codigo) in (2, 7)):
        p.error("--codigo deve ter 7 dígitos (município) ou 2 dígitos (UF)")
    try:
        print(f"Pronto: {processar(a.codigo, a.raw, a.processed)}")
    except (FileNotFoundError, ValueError) as e:
        sys.exit(f"Erro: {e}")

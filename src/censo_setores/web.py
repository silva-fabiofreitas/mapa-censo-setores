"""Arquivos lidos pelo mapa: comprimidos, com um resumo geral e uma pasta por município.

    geral/malha.geojson.gz      todos os setores, com contornos simplificados
    geral/resumo.csv.gz         só as variáveis usadas nos indicadores
    geral/dicionario.csv.gz     descrição das variáveis, se houver dicionário
    <município>/malha.geojson.gz   contornos detalhados
    <município>/<tema>.csv.gz      todas as variáveis do tema
"""

import gzip
from io import BytesIO
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from .indicadores import PERCENTUAIS, VALORES
from .tabelas import SETOR

# Em graus. Detalhes menores que uns 50 m somem no mapa do estado inteiro.
TOLERANCIA = 0.0005
CASAS_GERAL, CASAS_MUNICIPIO = 5, 6  # casas decimais: cerca de 1 m e 10 cm

# Além das variáveis dos indicadores, o mapa usa estas como peso ou divisor.
_EXTRAS = ["V0005", "V0007", "V06001", "AREA_KM2"]
# SITUACAO: Urbana ou Rural. NM_FCU: nome da favela ou comunidade urbana, ou "." se não for.
_NOMES = ["CD_MUN", "NM_MUN", "NM_BAIRRO", "NM_DIST", "SITUACAO", "NM_FCU"]


def variaveis_do_resumo() -> list[str]:
    usadas = {v for num, den in PERCENTUAIS.values() for v in num + den}
    return sorted(usadas | set(VALORES.values()) - {"NM_MUN"} | set(_EXTRAS))


def gravar(
    destino: Path,
    malha: gpd.GeoDataFrame,
    tabelas: dict[str, pd.DataFrame],
    juntas: pd.DataFrame,
    dicionario: pd.DataFrame | None,
) -> int:
    """Grava os arquivos do mapa em `destino` e devolve o número de municípios."""
    geral = destino / "geral"
    simples = malha[[SETOR, *[c for c in _NOMES if c in malha], malha.geometry.name]].copy()
    # Simplifica os limites comuns uma vez só, para não abrir frestas entre vizinhos.
    simples[malha.geometry.name] = shapely.coverage_simplify(malha.geometry.values, TOLERANCIA)
    _gravar_malha(simples, geral / "malha.geojson.gz", CASAS_GERAL)
    variaveis = [v for v in variaveis_do_resumo() if v in juntas]
    _gravar_csv(juntas[[SETOR, *variaveis]], geral / "resumo.csv.gz")
    if dicionario is not None:
        _gravar_csv(dicionario, geral / "dicionario.csv.gz")

    municipios = malha.groupby(_municipio(malha))
    for codigo, parte in municipios:
        _gravar_malha(parte, destino / codigo / "malha.geojson.gz", CASAS_MUNICIPIO)
    for tema, df in tabelas.items():
        for codigo, parte in df.groupby(_municipio(df)):
            _gravar_csv(parte, destino / codigo / f"{tema}.csv.gz")
    return len(municipios)


def _municipio(df: pd.DataFrame) -> pd.Series:
    return df[SETOR].str[:7]


def _gravar_malha(malha: gpd.GeoDataFrame, caminho: Path, casas: int) -> None:
    saida = BytesIO()
    malha.to_file(saida, driver="GeoJSON", layer="malha", COORDINATE_PRECISION=casas)
    _gravar_gz(saida.getvalue(), caminho)


def _gravar_csv(df: pd.DataFrame, caminho: Path) -> None:
    _gravar_gz(df.to_csv(index=False, lineterminator="\n").encode(), caminho)


def _gravar_gz(conteudo: bytes, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    # Nível 6: cerca de 10 vezes mais rápido que o 9 nestas tabelas, por uns 8% a mais de tamanho.
    # Sem a data no cabeçalho, dados iguais geram arquivos iguais, e o Git não vê mudança.
    caminho.write_bytes(gzip.compress(conteudo, 6, mtime=0))

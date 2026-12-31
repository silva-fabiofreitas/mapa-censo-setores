"""Leitura das tabelas .csv ou .xlsx do IBGE, filtradas por código de município ou UF."""

import re
import zipfile
from pathlib import Path

import pandas as pd

from .xlsx import ler_xlsx

SETOR = "CD_SETOR"
_COLUNA_SETOR = re.compile(r"^(CD_|COD_)?SETOR", re.IGNORECASE)


def ler_tabela(caminho: Path, prefixo: str, linhas_por_bloco: int = 20_000) -> pd.DataFrame:
    """Lê o .zip do IBGE e devolve só os setores cujo código começa com `prefixo`.

    `prefixo` pode ser o município (7 dígitos) ou a UF (2 dígitos, "33" = RJ).
    A tabela é lida em blocos, porque os arquivos são do Brasil inteiro.
    """
    with zipfile.ZipFile(caminho) as z:
        nomes = [n for n in z.namelist() if n.lower().endswith((".csv", ".xlsx"))]
        if len(nomes) != 1:
            raise ValueError(f"{caminho.name}: esperava 1 arquivo .csv ou .xlsx, achei {len(nomes)}")

        if nomes[0].lower().endswith(".xlsx"):
            with z.open(nomes[0]) as f:
                df = ler_xlsx(f, prefixo, lambda cols: _achar_coluna_setor(cols, caminho.name))
        else:
            df = _ler_csv(z, nomes[0], caminho.name, prefixo, linhas_por_bloco)

    if df.empty:
        raise ValueError(f"{caminho.name}: nenhum setor começa com {prefixo}")

    df = df.rename(columns={_achar_coluna_setor(df.columns, caminho.name): SETOR})
    df.columns = [c.strip().upper() for c in df.columns]
    variaveis = [c for c in df.columns if re.fullmatch(r"V\d{4,5}", c)]
    df = df[[SETOR, *variaveis]]
    df[SETOR] = df[SETOR].str.strip()
    df[variaveis] = df[variaveis].apply(para_numero)
    return df


def _ler_csv(
    z: zipfile.ZipFile, membro: str, nome: str, prefixo: str, linhas_por_bloco: int
) -> pd.DataFrame:
    with z.open(membro) as f:
        cabecalho = f.readline().decode("latin-1")
    separador = ";" if ";" in cabecalho else ","

    partes = []
    with z.open(membro) as f:
        # Tudo entra como texto: o código do setor não é número, e o "X" é sigilo.
        for bloco in pd.read_csv(
            f, sep=separador, dtype=str, encoding="latin-1", chunksize=linhas_por_bloco
        ):
            codigo = bloco[_achar_coluna_setor(bloco.columns, nome)].str.strip()
            partes.append(bloco[codigo.str.startswith(prefixo, na=False)])
    return pd.concat(partes, ignore_index=True)


def para_numero(s: pd.Series) -> pd.Series:
    """Converte texto em número. "X" (sigilo), "." (sem valor) e vazio viram NaN, nunca zero."""
    s = s.str.strip()
    s = s.mask(s.str.upper().isin(["X", ".", ""]))
    com_virgula = s.str.contains(",", na=False)
    s = s.mask(com_virgula, s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    # Qualquer outro texto inesperado gera erro, em vez de sumir em silêncio.
    return pd.to_numeric(s)


def _achar_coluna_setor(colunas, nome: str) -> str:
    for c in colunas:
        if _COLUNA_SETOR.match(c.strip().lstrip("ï»¿")):
            return c
    raise ValueError(f"{nome}: não achei a coluna do setor. É o arquivo 'por setores'?")

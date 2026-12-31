"""Leitura da malha de setores (GeoPackage ou shapefile)."""

from pathlib import Path

import geopandas as gpd

from .tabelas import SETOR


def ler_malha(caminho: Path, prefixo: str) -> gpd.GeoDataFrame:
    """Lê a malha, só com os setores cujo código começa com `prefixo`."""
    if not prefixo.isdigit():
        raise ValueError("O código deve ter só números")
    malha = gpd.read_file(caminho, where=f"{SETOR} LIKE '{prefixo}%'")
    if malha.empty:
        raise ValueError(f"{caminho.name}: nenhum setor começa com {prefixo}")
    geometria = malha.geometry.name
    malha = malha.rename(columns={c: c.upper() for c in malha.columns if c != geometria})
    return _unir_partes(malha, caminho.name)


def _unir_partes(malha: gpd.GeoDataFrame, nome: str) -> gpd.GeoDataFrame:
    """Une em uma só linha os setores que o IBGE separa em mais de um polígono."""
    if malha[SETOR].is_unique:
        return malha
    atributos = malha.drop(columns=malha.geometry.name).drop_duplicates()
    if not atributos[SETOR].is_unique:
        repetidos = atributos.loc[atributos[SETOR].duplicated(), SETOR].unique()
        raise ValueError(f"{nome}: setores repetidos com dados diferentes: {', '.join(repetidos)}")
    return malha.dissolve(by=SETOR, sort=False, as_index=False)[malha.columns]

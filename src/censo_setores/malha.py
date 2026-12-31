"""Leitura da malha (shapefile) de setores."""

from pathlib import Path

import geopandas as gpd

from .tabelas import SETOR


def ler_malha(caminho: Path, prefixo: str) -> gpd.GeoDataFrame:
    """Lê o .zip da malha, só com os setores cujo código começa com `prefixo`."""
    if not prefixo.isdigit():
        raise ValueError("O código deve ter só números")
    malha = gpd.read_file(caminho, where=f"{SETOR} LIKE '{prefixo}%'")
    if malha.empty:
        raise ValueError(f"{caminho.name}: nenhum setor começa com {prefixo}")
    geometria = malha.geometry.name
    return malha.rename(columns={c: c.upper() for c in malha.columns if c != geometria})

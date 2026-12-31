"""Testes com arquivos pequenos e inventados, no formato do IBGE."""

import zipfile

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from censo_setores.cli import processar
from censo_setores.indicadores import calcular
from censo_setores.tabelas import ler_tabela

CAMPOS, RIO = "3301009", "3304557"
S1, S2, OUTRO = CAMPOS + "05000001", CAMPOS + "05000002", RIO + "05000001"


def gravar_csv(pasta, nome, texto, encoding="utf-8"):
    caminho = pasta / f"{nome}.zip"
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr(f"{nome}.csv", texto.encode(encoding))
    return caminho


def test_filtra_municipio_e_trata_sigilo(tmp_path):
    p = gravar_csv(tmp_path, "t", f'"setor";"V06004"\n"{S1}";"1.234,56"\n"{S2}";"X"\n"{OUTRO}";"9"\n')
    df = ler_tabela(p, CAMPOS, linhas_por_bloco=1)
    assert df["CD_SETOR"].tolist() == [S1, S2]
    assert df["V06004"][0] == 1234.56
    assert pd.isna(df["V06004"][1])


def test_ponto_decimal_e_bom(tmp_path):
    p = gravar_csv(tmp_path, "t", f"CD_SETOR;V06004\n{S1};1234.56\n", "utf-8-sig")
    assert ler_tabela(p, "33")["V06004"][0] == 1234.56


def test_texto_inesperado_gera_erro(tmp_path):
    p = gravar_csv(tmp_path, "t", f"CD_SETOR;V0001\n{S1};abc\n")
    with pytest.raises(ValueError):
        ler_tabela(p, CAMPOS)


def test_percentual_nao_inventa_zero():
    nan = float("nan")
    df = pd.DataFrame({"CD_SETOR": ["a", "b", "c"], "V00900": [90, 90, 0], "V00901": [10, nan, 0]})
    r = calcular(df)["pct_nao_alfabetizados"]
    assert r[0] == 10
    assert pd.isna(r[1]) and pd.isna(r[2])


def test_fluxo_completo(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    gdf = gpd.GeoDataFrame(
        {"CD_SETOR": [S1, S2, OUTRO], "v0001": [100, 200, 300]},
        geometry=[box(i, 0, i + 1, 1) for i in range(3)],
        crs=4674,
    )
    gdf.to_file(tmp_path / "m.shp")
    with zipfile.ZipFile(raw / "RJ_setores_CD2022.zip", "w") as z:
        for ext in ("shp", "shx", "dbf", "prj"):
            z.write(tmp_path / f"m.{ext}", f"m.{ext}")
    gravar_csv(raw, "Agregados_por_setores_cor_ou_raca_BR", f"CD_SETOR;V01317\n{S1};25\n{S2};X\n{OUTRO};1\n")

    destino = processar(CAMPOS, raw, out)
    ind = pd.read_csv(destino / "indicadores.csv", dtype={"CD_SETOR": str})
    assert ind["moradores"].tolist() == [100, 200]
    assert ind["pct_brancos"][0] == 25 and pd.isna(ind["pct_brancos"][1])
    assert len(gpd.read_file(destino / "malha.geojson")) == 2


def test_pasta_vazia_avisa(tmp_path):
    with pytest.raises(FileNotFoundError):
        processar(CAMPOS, tmp_path, tmp_path / "out")

"""Testes com arquivos pequenos e inventados, no formato do IBGE."""

import gzip
import re
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from censo_setores.cli import processar
from censo_setores.indicadores import calcular
from censo_setores.malha import ler_malha
from censo_setores.tabelas import ler_tabela
from censo_setores.web import variaveis_do_resumo
from censo_setores.xlsx import ler_dicionario, ler_xlsx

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


def test_ponto_sozinho_e_valor_ausente(tmp_path):
    p = gravar_csv(tmp_path, "t", f"CD_SETOR;V06004;V06005\n{S1};1500.5;.\n")
    df = ler_tabela(p, "33")
    assert df["V06004"][0] == 1500.5 and pd.isna(df["V06005"][0])


def test_texto_inesperado_gera_erro(tmp_path):
    p = gravar_csv(tmp_path, "t", f"CD_SETOR;V0001\n{S1};abc\n")
    with pytest.raises(ValueError):
        ler_tabela(p, CAMPOS)


def gravar_xlsx(pasta, nome, linhas):
    """Monta um .xlsx mínimo como o do IBGE: números crus, textos compartilhados."""
    textos = []

    def celula(letra, n, v):
        if v is None:
            return ""
        if isinstance(v, str):
            textos.append(v)
            return f'<c r="{letra}{n}" t="s"><v>{len(textos) - 1}</v></c>'
        return f'<c r="{letra}{n}"><v>{v}</v></c>'

    corpo = "".join(
        f'<row r="{n}" x14ac:dyDescent="0.25">'
        + "".join(celula(letra, n, v) for letra, v in zip("ABCD", linha))
        + "</row>"
        for n, linha in enumerate(linhas, 1)
    )
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    interno = pasta / f"{nome}.xlsx"
    with zipfile.ZipFile(interno, "w") as x:
        x.writestr(
            "xl/worksheets/sheet1.xml",
            f'<worksheet {ns} xmlns:x14ac="x"><sheetData>{corpo}</sheetData></worksheet>',
        )
        itens = "".join(f"<si><t>{t}</t></si>" for t in textos)
        x.writestr("xl/sharedStrings.xml", f"<sst {ns}>{itens}</sst>")
    caminho = pasta / f"{nome}.zip"
    with zipfile.ZipFile(caminho, "w") as z:
        z.write(interno, interno.name)
    return caminho


def test_xlsx_filtra_e_trata_sigilo(tmp_path):
    p = gravar_xlsx(
        tmp_path,
        "t",
        [
            ["CD_setor", "V00900", "V00901"],
            [int(OUTRO), 1, 2],
            [int(S1), 90, 10.5],
            [S2, "X", None],
        ],
    )
    df = ler_tabela(p, CAMPOS)
    assert df["CD_SETOR"].tolist() == [S1, S2]
    assert df["V00900"][0] == 90 and df["V00901"][0] == 10.5
    assert pd.isna(df["V00900"][1]) and pd.isna(df["V00901"][1])


def test_xlsx_linhas_cortadas_entre_blocos(tmp_path):
    p = gravar_xlsx(tmp_path, "t", [["setor", "V0001"], [int(S1), 7], [int(OUTRO), 8], [int(S2), 9]])
    with zipfile.ZipFile(p) as z, z.open("t.xlsx") as f:
        df = ler_xlsx(f, CAMPOS, lambda cols: cols[0], bytes_por_bloco=13)
    assert df.values.tolist() == [[S1, "7"], [S2, "9"]]


def test_dicionario(tmp_path):
    gravar_xlsx(
        tmp_path,
        "d",
        [["Tema", "Variável", "Descrição"], ["Renda", "V06004", "Rendimento médio"], ["só tema"]],
    )
    assert ler_dicionario(tmp_path / "d.xlsx") == {"V06004": "Rendimento médio"}


def test_percentual_nao_inventa_zero():
    nan = float("nan")
    df = pd.DataFrame({"CD_SETOR": ["a", "b", "c"], "V00900": [90, 90, 0], "V00901": [10, nan, 0]})
    r = calcular(df)["pct_nao_alfabetizados"]
    assert r[0] == 10
    assert pd.isna(r[1]) and pd.isna(r[2])


def test_esgoto_soma_fossa_ligada_a_rede():
    nan = float("nan")
    df = pd.DataFrame(
        {
            "CD_SETOR": ["a", "b", "c"],
            "V00001": [100, 100, 100],
            "V00309": [60, nan, nan],
            "V00310": [20, 90, nan],
            "V00311": [15, 5, nan],
        }
    )
    r = calcular(df)
    assert r["pct_esgoto_rede"][:2].tolist() == [80, 90]
    assert r["pct_esgoto_rede_ou_fossa"][:2].tolist() == [95, 95]
    assert pd.isna(r["pct_esgoto_rede"][2])


def test_fluxo_completo(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    gdf = gpd.GeoDataFrame(
        {"CD_SETOR": [S1, S2, OUTRO], "NM_MUN": ["Campos dos Goytacazes"] * 2 + ["Rio de Janeiro"], "v0001": [100, 200, 300]},
        geometry=[box(i, 0, i + 1, 1) for i in range(3)],
        crs=4674,
    )
    gdf.to_file(raw / "RJ_setores_CD2022.gpkg")
    gravar_csv(raw, "Agregados_por_setores_cor_ou_raca_BR", f"CD_SETOR;V01317\n{S1};25\n{S2};X\n{OUTRO};1\n")

    destino = processar(CAMPOS, raw, out)
    ind = pd.read_csv(destino / "indicadores.csv", dtype={"CD_SETOR": str})
    assert ind.columns[:2].tolist() == ["CD_SETOR", "municipio"]
    assert ind["municipio"].tolist() == ["Campos dos Goytacazes"] * 2
    assert ind["moradores"].tolist() == [100, 200]
    assert ind["pct_brancos"][0] == 25 and pd.isna(ind["pct_brancos"][1])
    assert len(gpd.read_file(destino / "malha.geojson")) == 2


def test_arquivos_do_mapa(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    gpd.GeoDataFrame(
        {
            "CD_SETOR": [S1, S2, OUTRO],
            "NM_MUN": ["Campos", "Campos", "Rio"],
            "SITUACAO": ["Rural", "Urbana", "Urbana"],
            "NM_FCU": [".", ".", "Rocinha"],
            "v0001": [100, 200, 300],
        },
        geometry=[box(i, 0, i + 1, 1) for i in range(3)],
        crs=4674,
    ).to_file(raw / "RJ_setores_CD2022.gpkg")
    tema = "Agregados_por_setores_cor_ou_raca_BR"
    gravar_csv(raw, tema, f"CD_SETOR;V01317;V01999\n{S1};25;1\n{S2};X;2\n{OUTRO};1;3\n")
    destino = processar("33", raw, out)

    def ler(caminho):
        return pd.read_csv(destino / caminho, dtype={"CD_SETOR": str})

    def malha(caminho):
        return gpd.read_file(gzip.decompress((destino / caminho).read_bytes()))

    resumo = ler("geral/resumo.csv.gz")
    assert resumo.columns.tolist() == ["CD_SETOR", "V0001", "V01317"]  # V01999 não é indicador
    assert pd.isna(resumo["V01317"][1])
    geral = malha("geral/malha.geojson.gz")
    assert geral["CD_SETOR"].tolist() == [S1, S2, OUTRO]
    assert geral["SITUACAO"].tolist() == ["Rural", "Urbana", "Urbana"]
    assert geral["NM_FCU"].tolist() == [".", ".", "Rocinha"]
    assert malha(f"{CAMPOS}/malha.geojson.gz")["CD_SETOR"].tolist() == [S1, S2]
    assert ler(f"{CAMPOS}/cor_ou_raca.csv.gz")["V01999"].tolist() == [1, 2]
    assert ler(f"{RIO}/cor_ou_raca.csv.gz")["CD_SETOR"].tolist() == [OUTRO]

    antes = {p: p.read_bytes() for p in destino.rglob("*.gz")}
    processar("33", raw, out)
    assert antes == {p: p.read_bytes() for p in destino.rglob("*.gz")}


def test_resumo_tem_tudo_que_o_mapa_usa():
    pagina = (Path(__file__).parents[1] / "site/index.html").read_text(encoding="utf-8")
    indicadores = pagina[pagina.index("const IND=") : pagina.index("const RAMP=")]
    usadas = set(re.findall(r"'(V\d{4,5}|AREA_KM2)'", indicadores))
    assert usadas and usadas <= set(variaveis_do_resumo())


def test_malha_une_setor_em_partes(tmp_path):
    def gravar(moradores):
        gpd.GeoDataFrame(
            {"CD_SETOR": [S2, S1, S2], "v0001": moradores},
            geometry=[box(i, 0, i + 1, 1) for i in (0, 2, 4)],
            crs=4674,
        ).to_file(tmp_path / "m.gpkg")
        return ler_malha(tmp_path / "m.gpkg", CAMPOS)

    malha = gravar([200, 100, 200])
    assert malha["CD_SETOR"].tolist() == [S2, S1]
    assert malha["V0001"].tolist() == [200, 100]
    assert malha.geometry.area.tolist() == [2, 1]
    with pytest.raises(ValueError, match="dados diferentes"):
        gravar([200, 100, 999])


def test_pasta_vazia_avisa(tmp_path):
    with pytest.raises(FileNotFoundError):
        processar(CAMPOS, tmp_path, tmp_path / "out")

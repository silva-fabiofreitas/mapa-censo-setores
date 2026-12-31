"""Pastas, código padrão e nomes dos arquivos do IBGE."""

from pathlib import Path

# Rode os comandos a partir da raiz do repositório.
RAW = Path("data/raw")
PROCESSED = Path("data/processed")

RIO_DE_JANEIRO = "33"  # UF: todos os municípios do estado

MALHA = "*_setores_CD2022*.gpkg"  # Malha -> padrão do nome do arquivo em data/raw.

DICIONARIOS = "dicionario_de_dados*.xlsx"  # Pode haver mais de um.

# Tema -> padrão do nome do arquivo em data/raw.
# O IBGE muda a data no fim do nome quando atualiza, por isso o "*".
TEMAS = {
    "renda": "Agregados_por_setores_renda_responsavel*.zip",
    "domicilio1": "Agregados_por_setores_caracteristicas_domicilio1*.zip",
    "domicilio2": "Agregados_por_setores_caracteristicas_domicilio2*.zip",
    "cor_ou_raca": "Agregados_por_setores_cor_ou_raca*.zip",
    "alfabetizacao": "Agregados_por_setores_alfabetizacao*.zip",
    "entorno": "Agregados_por_setores_entorno*.zip",
}


def encontrar(padrao: str, pasta: Path = RAW) -> Path | None:
    """Devolve o arquivo que casa com o padrão, ou None se não houver."""
    achados = sorted(pasta.glob(padrao))
    if len(achados) > 1:
        nomes = ", ".join(a.name for a in achados)
        raise ValueError(f"Mais de um arquivo para {padrao}: {nomes}. Deixe só um.")
    return achados[0] if achados else None

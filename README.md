# Mapa do Censo por setor

Processamento em Python e mapa interativo dos setores censitários do Censo 2022 (IBGE), começando por Campos dos Goytacazes.

## Estrutura

```
data/raw/           .zip originais do IBGE (não vão para o Git)
data/processed/     arquivos filtrados, uma pasta por código
src/censo_setores/
  config.py         pastas, município padrão e nomes dos arquivos
  tabelas.py        lê e filtra os .csv com pandas
  malha.py          lê e filtra o shapefile com geopandas
  indicadores.py    fórmulas dos indicadores
  cli.py            comando censo-setores
tests/              testes com dados inventados
site/index.html     mapa interativo
```

## Processar os dados

1. Instale o [uv](https://docs.astral.sh/uv/) e, na raiz do repositório, rode `uv sync`.
2. Baixe os arquivos e coloque os .zip em `data/raw/`, sem descompactar nem renomear. Os que faltarem são pulados.
3. Rode:

```bash
uv run censo-setores                    # Campos dos Goytacazes (3301009)
uv run censo-setores --codigo 3304557   # outro município
uv run censo-setores --codigo 33        # estado do RJ inteiro
```

O resultado vai para `data/processed/<código>/`: `malha.geojson`, um .csv por tema e `indicadores.csv`.

### Arquivos do IBGE

Todos partem de <https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/>.

| Tema | Pasta | Nome começa com |
|---|---|---|
| Malha do RJ | `Agregados_por_Setores_Censitarios/malha_com_atributos/setores/shp/UF/RJ` | `RJ_setores_CD2022` |
| Renda | `Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel` | `Agregados_por_setores_renda_responsavel` (csv) |
| Total de domicílios | `Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv` | `Agregados_por_setores_caracteristicas_domicilio1` |
| Água, esgoto e lixo | a mesma | `Agregados_por_setores_caracteristicas_domicilio2` |
| Cor ou raça | a mesma | `Agregados_por_setores_cor_ou_raca` |
| Alfabetização | a mesma | `Agregados_por_setores_alfabetizacao` |
| Entorno | `Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_entorno_dos_domicilios/Agregados_por_Setor_csv` | `Agregados_por_setores_entorno` |

O dicionário de dados fica em `Agregados_por_Setores_Censitarios`.

### Usar no seu código

```python
from pathlib import Path
from censo_setores.tabelas import ler_tabela

df = ler_tabela(Path("data/raw/Agregados_por_setores_alfabetizacao_BR.zip"), "3301009")
```

Ao reler os .csv gerados, mantenha o código do setor como texto: `pd.read_csv(caminho, dtype={"CD_SETOR": str})`.

### Testes

```bash
uv run pytest
```

## Mapa

Abra `site/index.html` no navegador e arraste os .zip originais do IBGE para a página. O mapa ainda não lê os arquivos de `data/processed/`.

## Limites

- Cada polígono é a soma de um setor, não um domicílio.
- A renda é a do responsável pelo domicílio com rendimento, não a renda per capita.
- O IBGE omite valores por sigilo ("X"). Eles ficam vazios, nunca zero.
- O código foi testado com arquivos montados no formato do IBGE, ainda não com os originais.

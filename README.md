# Mapa do Censo por setor

Processamento em Python e mapa interativo dos setores censitários do Censo 2022 (IBGE), para todos os municípios do estado do Rio de Janeiro.

**Abrir o mapa: <https://censo.cidade-em-mapas.com.br/>**

- **Mapa:** renda, população, saneamento e outros indicadores por setor, com ranking, histograma e boxplot. Abre em tela cheia e aceita fundo do OpenStreetMap ou de satélite (Esri), com transparência ajustável. O satélite é ligado ao escolher um município.
- **Relações:** correlação entre os indicadores e dispersão por setor.
- **Prioridades:** setores que atendem aos critérios escolhidos, com lista em CSV.
- **Dados e notas:** fontes, variáveis e critérios de cálculo.

## Rodar o mapa no seu computador

O mapa lê os arquivos `.gz` de `data/processed/33/`. O navegador só permite isso por um servidor, então, na raiz do repositório, rode:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

e abra <http://localhost:8000/site/>. Para ver só um município já processado, use `http://localhost:8000/site/?codigo=3301009`.

## Processar os dados

1. Instale o [uv](https://docs.astral.sh/uv/) e, na raiz do repositório, rode `uv sync`.
2. Baixe os arquivos e coloque os .zip em `data/raw/`, sem descompactar nem renomear. Os que faltarem são pulados. O .zip de cada tema pode conter um .csv ou um .xlsx.
3. Rode:

```bash
uv run censo-setores                    # todos os municípios do RJ (33)
uv run censo-setores --codigo 3301009   # só um município (Campos dos Goytacazes)
```

O resultado vai para `data/processed/<código>/`: `malha.geojson`, um .csv por tema, `dicionario.csv` (se os dicionários de dados estiverem em `data/raw/`) e `indicadores.csv`, que traz também o nome do município (vindo da malha). Esses arquivos são para análise e não vão para o Git: o comando os recria.

O comando grava também os arquivos do mapa, comprimidos, que vão para o Git:

```
data/processed/33/
  geral/malha.geojson.gz        todos os setores, com contornos simplificados
  geral/resumo.csv.gz           variáveis usadas nos indicadores
  geral/dicionario.csv.gz       descrição das variáveis
  3301009/malha.geojson.gz      um município, com contornos detalhados
  3301009/<tema>.csv.gz         um município, com todas as variáveis do tema
```

O pandas lê os `.csv.gz` direto. Mantenha o código do setor como texto: `pd.read_csv(caminho, dtype={"CD_SETOR": str})`.

### Arquivos do IBGE

Todos partem de <https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/>.

| Tema | Pasta | Nome começa com |
|---|---|---|
| Malha do RJ | `Agregados_por_Setores_Censitarios/malha_com_atributos/setores/gpkg/UF/RJ` | `RJ_setores_CD2022` (.gpkg) |
| Renda | `Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel` | `Agregados_por_setores_renda_responsavel` (csv) |
| Total de domicílios | `Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv` | `Agregados_por_setores_caracteristicas_domicilio1` |
| Água, esgoto e lixo | a mesma | `Agregados_por_setores_caracteristicas_domicilio2` |
| Cor ou raça | a mesma | `Agregados_por_setores_cor_ou_raca` |
| Alfabetização | a mesma | `Agregados_por_setores_alfabetizacao` |
| Entorno | `Agregados_por_Setores_Censitarios_Caracteristicas_urbanisticas_do_entorno_dos_domicilios/Agregados_por_Setor_csv` | `Agregados_por_setores_entorno` |

O dicionário de dados fica em `Agregados_por_Setores_Censitarios`.

## Testes

```bash
uv run pytest
```

## Estrutura

```
data/raw/           .zip originais do IBGE (não vão para o Git)
data/processed/     arquivos filtrados, uma pasta por código
src/censo_setores/
  config.py         pastas, código padrão e nomes dos arquivos
  tabelas.py        lê e filtra as tabelas (.csv ou .xlsx) com pandas
  xlsx.py           lê em fluxo as planilhas .xlsx grandes
  malha.py          lê e filtra a malha com geopandas
  indicadores.py    fórmulas dos indicadores
  web.py            arquivos comprimidos lidos pelo mapa
  cli.py            comando censo-setores
docs/               plano das análises
tests/              testes com dados inventados
site/index.html     mapa interativo
site/graficos.js    histograma, caixas (boxplot), correlação e dispersão
site/style.css      visual (design system Descritores v2, o mesmo do painel do Saeb)
```

## Limites

- Cada polígono é a soma de um setor, não um domicílio.
- A renda é a do responsável pelo domicílio com rendimento, não a renda per capita.
- O indicador de esgoto na rede soma a rede geral ou pluvial (V00309) e a fossa ligada à rede (V00310). Outro indicador inclui a fossa séptica sem ligação (V00311). Eles medem coleta ou destino, não tratamento do esgoto.
- O IBGE omite valores por sigilo ("X") ou por não existirem ("."). Eles ficam vazios, nunca zero.
- As fontes, o cálculo de cada indicador e os cuidados ao interpretar estão em [Dados e notas](https://censo.cidade-em-mapas.com.br/site/#ver-dados).

## Autor

Fábio Freitas da Silva: [Lattes](https://lattes.cnpq.br/9219820797908414) · [LinkedIn](https://www.linkedin.com/in/f%C3%A1bio-freitas-60129a9a). Projeto independente, sem vínculo com o IBGE.

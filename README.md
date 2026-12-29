# Mapa do Censo por setor

Mapa interativo dos setores censitários do Censo 2022 (IBGE). Abre em Campos dos Goytacazes e permite trocar para outros municípios do Rio de Janeiro ou para o estado todo.

## Como usar

1. Abra `index.html` no navegador, de preferência em um computador.
2. Em "Dados do IBGE", baixe a malha de setores do RJ e a renda do responsável.
3. Arraste os arquivos .zip para a página, sem descompactar.

Sem os arquivos, a página mostra uma cidade inventada, só de demonstração. Os outros temas (saneamento, cor ou raça, alfabetização, entorno) precisam dos respectivos arquivos, com link na própria página.

Os arquivos são lidos no navegador e não são enviados a nenhum servidor. Os dados do IBGE não estão neste repositório.

## Limites

- Cada polígono é a soma de um setor, não um domicílio.
- A renda é a do responsável pelo domicílio com rendimento, não a renda per capita.
- O IBGE omite valores de setores muito pequenos e contagens de 1 ou 2. Eles aparecem como "sem dado".
- O app foi testado com arquivos montados no formato do IBGE, ainda não com os originais.

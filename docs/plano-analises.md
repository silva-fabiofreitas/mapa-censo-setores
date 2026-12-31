# Plano: análises para apoiar políticas públicas

Situação: **etapas 1 a 4 prontas**; etapa 5 por fazer. Escrito em 31/12/2026. Os números foram calculados com os arquivos de `data/processed/33/` e com a malha em `data/raw/`.

## Objetivo

Hoje o mapa mostra onde cada indicador é alto ou baixo. O plano acrescenta telas que respondem a quatro perguntas de quem decide:

1. Como o indicador se distribui, e onde a desigualdade é maior? (histograma e boxplot)
2. Que carências andam juntas? (dispersão e matriz de correlação)
3. Onde agir primeiro, e quantas pessoas isso alcança? (prioridades)
4. O que mudou desde 2022? (acompanhamento, depende de novas fontes)

## Etapa 1: base corrigida (pronta)

Estes itens mudam os resultados de todas as telas, por isso vieram primeiro.

| Item | Como era | O que foi feito |
|---|---|---|
| Esgoto na rede | Só conta a V00309 (rede geral ou pluvial). Fica de fora a V00310, fossa **ligada à rede** | O indicador principal soma V00309 + V00310. Há outro, "na rede ou em fossa séptica", com a V00311 |
| Urbano e rural | `SITUACAO` existe na malha original, mas não chegava ao mapa | Está em `geral/malha.geojson.gz` e no filtro "Setores" |
| Favelas e comunidades urbanas | `CD_FCU` e `NM_FCU` existem na malha original, mas não chegavam ao mapa | `NM_FCU` está na malha geral e no filtro. `CD_FCU` ficou de fora porque nada o usa |
| Entorno | O arquivo não está em `data/raw/`, e o indicador de árvores aparece sem dados | O indicador some da lista enquanto não houver dado e volta sozinho quando o arquivo for processado |

O efeito da definição de esgoto, no estado inteiro:

| Definição | Domicílios atendidos | Domicílios fora |
|---|---:|---:|
| Antiga (V00309) | 78,8% | 1.279 mil |
| **Na rede** (+ V00310), a principal | 84,6% | 946 mil |
| Com fossa séptica não ligada (+ V00311) | 90,7% | 573 mil |

Cada linha usa os setores que têm ao menos uma das variáveis: 38.325, 39.495 e 39.797. A definição antiga deixava de fora setores com quase nenhum domicílio na rede geral, porque o IBGE omite contagens de 1 ou 2.

Essa omissão quase não afeta a soma. Comparando com o total de domicílios de cada setor, cada valor omitido representa no máximo 2 domicílios. Por isso ele conta como zero quando outra parcela foi divulgada.

O que os recortes mostram, no estado:

| Setores | Quantidade | Moradores | Na rede | Na rede ou em fossa séptica |
|---|---:|---:|---:|---:|
| Urbanos | 38.688 | 15.718.678 | 86,0% | 91,6% |
| Rurais | 2.940 | 336.496 | 9,8% | 46,4% |
| Favelas e comunidades urbanas | 4.908 | 2.142.791 | 81,7% | 85,9% |
| Fora delas | 36.792 | 13.912.383 | 85,0% | 91,4% |

Outros 72 setores não têm classificação de urbano ou rural, por exemplo áreas de água.

Estar na rede não significa esgoto tratado: a categoria do IBGE inclui a rede pluvial. Para o tratamento, é preciso outra fonte, como o SINISA, por município.

Limite: em recortes pequenos, um município pode ter poucos setores e aparecer com 0% ou 100%. Por isso o ranking e os cartões avisam quando há menos de 10 setores com dado.

## Organização das telas

| Aba | Conteúdo |
|---|---|
| **Mapa** | Mapa, ranking, histograma e boxplot |
| **Relações** | Matriz de correlação, dispersão e mapa do grupo escolhido |
| **Prioridades** | Critérios, lista de setores e CSV |
| **Dados e notas** | A atual, com as notas de método das novas telas |

O filtro de município vale para todas as abas.

## Etapa 2: distribuição na aba Mapa (pronta)

**Histograma**
- Mostra quantos setores há em cada faixa do indicador, com as cores da legenda do mapa.
- Traz linhas verticais com o valor do município e o do estado.
- Renda precisa de um limite no eixo: o máximo é R$ 177.068 e 95% dos setores ficam abaixo de R$ 9.771. A última barra reúne o que passa do limite, com rótulo "ou mais".

**Boxplot**
- Uma caixa por bairro, ou por município na visão do estado, ordenada pela mediana.
- Mostra a caixa (quartis), a mediana e os extremos em 5% e 95%.
- Grupos com menos de 10 setores aparecem como pontos, sem caixa.
- Serve bem para renda, alfabetização e cor ou raça. Em água, esgoto e lixo a caixa fica espremida em 100%: na água, a mediana é 98,6%. Nesses, o histograma vem primeiro.

## Etapa 3: aba Relações, correlação e dispersão (pronta)

As duas peças funcionam juntas: a matriz mostra **quais** pares olhar, e a dispersão mostra **como** é a relação. Clicar numa célula da matriz abre o par na dispersão.

### Matriz de correlação

- **Medida: Spearman**, que compara a ordem dos setores. Pearson é distorcido por valores extremos de renda: entre renda e pessoas que não sabem ler dá −0,32, contra −0,63 em Spearman.
- **Indicadores:** renda média, água, esgoto, lixo, não sabem ler, cor ou raça, moradores por domicílio e densidade. A renda mediana fica fora, por repetir a média.
- **Forma:** só o triângulo inferior, com o número em cada célula. Cor divergente do design system: ferrugem para negativo, cinza no zero, petróleo para positivo.
- **Pares:** cada célula usa os setores que têm os dois valores, e o balão mostra quantos são. Com menos de 30 setores, a célula fica vazia e diz o motivo.
- **Celular:** a matriz vira uma lista dos pares, do mais forte para o mais fraco.

Correlações no estado (Spearman, por setor):

| | Renda | Água | Esgoto | Lixo |
|---|---:|---:|---:|---:|
| Água | 0,34 | | | |
| Esgoto na rede | 0,32 | 0,60 | | |
| Lixo | 0,26 | 0,23 | 0,34 | |
| Não sabem ler | −0,63 | −0,42 | −0,47 | −0,34 |

O resultado muda conforme o município, por isso a matriz precisa seguir o filtro:

| Município | Renda × não sabem ler | Renda × esgoto |
|---|---:|---:|
| Niterói | −0,76 | 0,56 |
| Rio de Janeiro | −0,75 | 0,29 |
| Campos dos Goytacazes | −0,74 | 0,59 |
| São Gonçalo | −0,56 | 0,39 |
| Maricá | −0,63 | 0,01 |

Leitura: em Maricá, setores mais ricos e mais pobres quase não diferem no acesso à rede de esgoto. Em Niterói e Campos, a renda faz diferença.

### Dispersão

- **Um ponto por setor**, com escolha dos eixos X e Y. Abre em renda × não sabem ler.
- **Renda em escala logarítmica**, avisada no eixo.
- **Excesso de pontos:** na visão do estado são até 41.700 setores. Nela, o gráfico mostra densidade em células coloridas. No município, mostra pontos semitransparentes.
- **Linhas de corte** nos dois eixos: a mediana do recorte ou, em água, esgoto e lixo, no máximo 90%. Em Niterói a mediana de esgoto é 99,3%, e sem esse teto um setor com 98% entraria em "menos esgoto". As linhas dividem o gráfico em quatro quadrantes com nome, como "renda baixa e pouco esgoto".
- **Lista de territórios:** os municípios ou bairros com mais moradores no grupo escolhido.
- **Ligação com o mapa:** passar o mouse num ponto destaca o setor. Clicar num quadrante pinta no mapa os setores dele. É isso que transforma a relação em território.
- **Sem linha de tendência** na primeira versão: ela sugere causa e se ajusta mal a percentuais acumulados em 100%.

### Cuidados de leitura, sempre visíveis na aba

- Correlação não indica causa.
- O dado é do setor, não da pessoa. "Setores pobres têm menos esgoto" não permite dizer o mesmo de cada família.
- Percentuais de cor ou raça somam quase 100% entre si. A correlação de −0,86 entre brancos e pardos vem em boa parte dessa conta.
- Setores vizinhos se parecem, então a tela não mostra "significância estatística".
- Renda e alfabetização só têm os dois valores em 81% dos setores. Os omitidos pelo sigilo não são um grupo aleatório.

## Etapa 4: aba Prioridades (pronta)

- A pessoa escolhe os critérios e os cortes. Exemplo: renda entre os 25% menores **e** menos de 50% dos domicílios com esgoto na rede.
- A tela mostra os setores no mapa, o total de moradores e de domicílios afetados e a lista por bairro.
- O corte de renda pode ser do **estado** (igual em todo lugar, permite comparar municípios) ou do **município** (aponta os setores mais pobres de cada cidade). Usa todos os setores com dado, mesmo com um filtro ligado.
- Um setor sem dado em algum critério não entra na lista. A tela diz quantos setores com moradores ficaram nessa situação.
- A lista é ordenada pelo **número de domicílios sem o serviço**, não só pelo percentual.
- O CSV leva o código do setor, para cruzar com outros sistemas, e os critérios usados. Sai no formato do Excel em português: ponto e vírgula e vírgula decimal. No pandas, leia com `sep=";", decimal=",", dtype={"setor": str}`.
- Não há nota única que misture os indicadores: os pesos seriam uma decisão política escondida na conta.

## Acompanhamento

O Censo 2022 é a linha de base, uma foto única. A evolução depende de fontes periódicas, quase sempre por **município** e não por setor. Candidatas: SINISA (saneamento), CadÚnico e o painel do Saeb. Ainda é preciso verificar formato, periodicidade e condições de uso de cada uma.

## Etapas

| Etapa | Entrega | Depende de |
|---|---|---|
| 1 (pronta) | Base corrigida: esgoto, urbano e rural, favelas | – |
| 2 (pronta) | Histograma e boxplot na aba Mapa | – |
| 3 (pronta) | Aba Relações: matriz e dispersão, com ligação ao mapa | 1 |
| 4 (pronta) | Aba Prioridades com CSV | 1 |
| 5 | Acompanhamento | Escolha das fontes |

### Onde mexer

- `site/index.html`: indicadores em `IND`, abas e gráficos. Os gráficos ficam em `site/graficos.js`.
- `site/style.css`: escala divergente `div-1` a `div-7`, que já existe no design system.

### Como saber que está pronto

- As correlações da página batem com as calculadas em Python, para o estado e para dois municípios.
- O histograma soma o mesmo número de setores com dado que o cartão de resumo.
- Todo gráfico tem balão, texto alternativo e tabela equivalente.
- As telas funcionam no tema escuro e em 390 px de largura.
- A visão do estado, com todos os setores, responde sem travar a página.

## Decisões tomadas

1. **Esgoto:** a definição principal é a rede mais a fossa ligada à rede. A versão com fossa séptica é um segundo indicador.
2. **Prioridades:** os cortes iniciais são os 25% de menor renda e menos de 50% de esgoto na rede, ajustáveis na tela.
3. **Entorno:** o indicador fica escondido até o arquivo ser baixado.

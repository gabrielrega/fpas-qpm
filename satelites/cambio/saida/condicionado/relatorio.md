# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-23 · condicionado (casa: 2026-12-gabriel-rega-202612171444.resultado.json) · casa 2026-12-gabriel-rega-202612171444.resultado.json; PTAX até 23/12/2026 · gerada em 2026-12-24 00:57 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global? E que trajetória projetar: passeio aleatório, a termo, BEER ou a combinação?

## Destaques

- No 2028Q4, câmbio de 5,79 R$/US$ na casa e de 6,08 no BEER com as premissas dela (5,78 com os fundamentos parados)
- O equilíbrio vai de 1,1 para 7,0 (100·log, + = depreciação); o que mais move: juro real (6,2)
- Sensibilidade: com a produtividade projetada também, o câmbio implícito iria a 7,14
- Conferência de coerência, sem sugestão de tune: projetar os fundamentos não melhorou o BEER fora da amostra

![Câmbio da casa e BEER com as premissas dela](grafico-1.png)

## Resultados

**Câmbio real de equilíbrio com as premissas da casa**

| Trimestre | BEER | Juro real | Ativos externos | Termos de troca | Produtividade (fora do BEER) |
|---|---|---|---|---|---|
| 2027Q1 | 3,85 | 2,92 | -0,13 | -0,00 | 8,00 |
| 2027Q2 | 5,59 | 4,67 | -0,14 | -0,00 | 10,52 |
| 2027Q3 | 6,36 | 5,45 | -0,16 | -0,00 | 13,00 |
| 2027Q4 | 6,53 | 5,64 | -0,18 | -0,00 | 15,58 |
| 2028Q1 | 6,81 | 5,95 | -0,20 | -0,00 | 18,23 |
| 2028Q2 | 6,97 | 6,13 | -0,22 | -0,00 | 20,92 |
| 2028Q3 | 7,03 | 6,22 | -0,25 | -0,00 | 23,64 |
| 2028Q4 | 6,98 | 6,19 | -0,27 | -0,00 | 26,37 |

*100·log, + = depreciação. As colunas de fundamentos são a contribuição de cada um à variação do BEER desde 2026Q3 (1,06). Selic, inflação, PIB e EUA da casa; transações correntes da edição independente de contas externas; termos de troca parados. A produtividade projetada piorou o BEER fora da amostra e não entra na coluna BEER.*

**Câmbio da casa e câmbio implícito no BEER**

| Trimestre | Casa | BEER com premissas da casa | BEER parado | Com produtividade projetada |
|---|---|---|---|---|
| 2027Q1 | 5,610 | 5,711 | 5,698 | 5,750 |
| 2027Q2 | 5,652 | 5,759 | 5,717 | 5,881 |
| 2027Q3 | 5,679 | 5,812 | 5,724 | 6,049 |
| 2027Q4 | 5,700 | 5,871 | 5,730 | 6,244 |
| 2028Q1 | 5,725 | 5,929 | 5,738 | 6,454 |
| 2028Q2 | 5,748 | 5,984 | 5,750 | 6,676 |
| 2028Q3 | 5,771 | 6,035 | 5,765 | 6,907 |
| 2028Q4 | 5,793 | 6,082 | 5,784 | 7,144 |

*R$/US$, média do trimestre, a partir da PTAX de 23/12/2026. Só conferência: não gera sugestão de tune.*

## Avaliação

<span class='selo nao_passa'>não passa na avaliação</span> Critério: projetar os fundamentos erra menos que mantê-los parados, fora da amostra

**Avaliação fora da amostra**

| Fundamentos do BEER | RMSE 4 tri | RMSE 8 tri |
|---|---|---|
| Parados (em uso) | 14,65 | 20,64 |
| Realizados (teto do ganho) | 13,88 | 18,98 |
| Juro real e ativos externos projetados | 14,63 | 21,44 |
| Também a produtividade projetada | 15,69 | 25,61 |

*Origens 2012T4–2026T2. Avaliação em analises/teste_cambio_7a.py e no ADR 0059.*

## Método

Reprodução em Python do brl-decomp (Evans e Gomez, 2026, FMI WP/26/249). BVAR diário desde 2008
com seis variáveis em variação: juro prefixado de 10 anos (curva do Tesouro Direto), BRL/USD
(PTAX), S&P 500, Treasury de 10 anos, Ibovespa e termos de troca (cesta de futuros de commodities
ponderada pela pauta). Priori Minnesota por observações artificiais, quatro defasagens, 1.000
sorteios aceitos. Seis choques identificados por sinais no impacto: risco doméstico, política
monetária doméstica, política monetária dos EUA, notícias macro dos EUA, risco global e termos de
troca. A decomposição histórica soma, para cada choque, a convolução dos choques estruturais com a
resposta ao impulso em 60 dias; o resto é o drift.

Opções de projeção (ADR 0048), todas a partir da PTAX do último dia: passeio aleatório; a termo,
pela paridade coberta com a curva prefixada do Tesouro Direto (Nelson-Siegel) e os Treasuries;
BEER, câmbio real de equilíbrio por MQO dinâmico sobre termos de troca (Funcex), produtividade
relativa (PIB por ocupado, Brasil sobre EUA), ativos externos líquidos (% do PIB) e diferencial de
juro real ex ante, com correção de erros para a volta ao equilíbrio e a inflação esperada (Focus e
Fed de Cleveland) para passar ao nominal; e a combinação, média simples dos logs das três. Cada
opção é avaliada fora da amostra contra o passeio aleatório, com origens trimestrais desde 2012.

Para o QPM, o satélite sugere o câmbio médio do trimestre corrente (PTAX observada e passeio
aleatório no resto) e o juro real neutro do trimestre (o do último trimestre do QPM mais o efeito
do risco doméstico sobre o juro de 10 anos desde então), um canal do prêmio de risco. As sugestões
não dependem da projeção da casa. Cada opção de projeção sugere o câmbio médio dos oito trimestres seguintes; o
BEER sugere também o câmbio real de equilíbrio (L_Z_BAR) no primeiro deles.

O modo condicionado projeta os fundamentos do BEER com a Selic, a inflação, o PIB e os EUA da casa e
compara o câmbio que ele implica com o da casa. É conferência de coerência, sem sugestões de tune:
projetar os fundamentos não melhorou o BEER fora da amostra (ADR 0059).

## Fontes

- **Base do QPM**: vintages/2026-12-23-14/base.csv
- **Contas externas**: edição independente do satélite

*FPAS · satélite cambio · só dados públicos.*

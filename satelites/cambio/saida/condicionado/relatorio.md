# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-23 · condicionado (casa: 2026-12-gabriel-rega-202612240350.resultado.json) · casa 2026-12-gabriel-rega-202612240350.resultado.json; PTAX até 23/12/2026 · gerada em 2026-12-24 13:11 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global? E que trajetória projetar: passeio aleatório, a termo, BEER ou a combinação?

## Destaques

- No 2028Q4, câmbio de 5,78 R$/US$ na casa e de 6,09 no BEER com as premissas dela (5,78 com os fundamentos parados)
- O equilíbrio vai de 1,1 para 5,8 (100·log, + = depreciação); o que mais move: juro real (4,5)
- Sensibilidade: com a produtividade projetada também, o câmbio implícito iria a 6,97
- Conferência de coerência, sem sugestão de tune: projetar os fundamentos não melhorou o BEER fora da amostra

![Câmbio da casa e BEER com as premissas dela](grafico-1.png)

## Resultados

**Câmbio real de equilíbrio com as premissas da casa**

| Trimestre | BEER | Juro real | Ativos externos | Termos de troca | Produtividade (fora do BEER) |
|---|---|---|---|---|---|
| 2027Q1 | 4,20 | 3,17 | -0,04 | -0,00 | 7,82 |
| 2027Q2 | 6,13 | 5,04 | 0,03 | -0,00 | 9,46 |
| 2027Q3 | 7,04 | 5,89 | 0,09 | -0,00 | 11,08 |
| 2027Q4 | 7,19 | 5,98 | 0,15 | -0,00 | 12,91 |
| 2028Q1 | 7,15 | 5,90 | 0,18 | -0,00 | 14,96 |
| 2028Q2 | 6,89 | 5,62 | 0,21 | -0,00 | 17,18 |
| 2028Q3 | 6,43 | 5,14 | 0,23 | -0,00 | 19,50 |
| 2028Q4 | 5,82 | 4,50 | 0,25 | -0,00 | 21,90 |

*100·log, + = depreciação. As colunas de fundamentos são a contribuição de cada um à variação do BEER desde 2026Q3 (1,06). Selic, inflação, PIB e EUA da casa; transações correntes da edição independente de contas externas; termos de troca parados. A produtividade projetada piorou o BEER fora da amostra e não entra na coluna BEER.*

**Câmbio da casa e câmbio implícito no BEER**

| Trimestre | Casa | BEER com premissas da casa | BEER parado | Com produtividade projetada |
|---|---|---|---|---|
| 2027Q1 | 5,698 | 5,713 | 5,698 | 5,750 |
| 2027Q2 | 5,717 | 5,764 | 5,717 | 5,883 |
| 2027Q3 | 5,724 | 5,822 | 5,724 | 6,046 |
| 2027Q4 | 5,730 | 5,888 | 5,730 | 6,227 |
| 2028Q1 | 5,738 | 5,952 | 5,738 | 6,414 |
| 2028Q2 | 5,750 | 6,009 | 5,750 | 6,601 |
| 2028Q3 | 5,765 | 6,057 | 5,765 | 6,786 |
| 2028Q4 | 5,784 | 6,093 | 5,784 | 6,969 |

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

- **Base do QPM**: vintages/2026-12-24-9/base.csv
- **Contas externas**: edição independente do satélite

*FPAS · satélite cambio · só dados públicos.*

# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-31 · condicionado (casa: 2027-01-2-gabriel-rega-202701010924.resultado.json) · casa 2027-01-2-gabriel-rega-202701010924.resultado.json; PTAX até 31/12/2026 · gerada em 2027-01-01 09:27 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global? E que trajetória projetar: passeio aleatório, a termo, BEER ou a combinação?

## Destaques

- No 2028Q4, câmbio de 5,59 R$/US$ na casa e de 6,01 no BEER com as premissas dela (5,78 com os fundamentos parados)
- O equilíbrio vai de 0,9 para 6,2 (100·log, + = depreciação); o que mais move: juro real (5,0)
- Sensibilidade: com a produtividade projetada também, o câmbio implícito iria a 6,88
- Conferência de coerência, sem sugestão de tune: projetar os fundamentos não melhorou o BEER fora da amostra

![Câmbio da casa e BEER com as premissas dela](grafico-1.png)

## Resultados

**Câmbio real de equilíbrio com as premissas da casa**

| Trimestre | BEER | Juro real | Ativos externos | Termos de troca | Produtividade (fora do BEER) |
|---|---|---|---|---|---|
| 2027Q1 | 3,13 | 2,27 | -0,04 | -0,00 | 7,82 |
| 2027Q2 | 4,54 | 3,62 | 0,02 | -0,00 | 9,59 |
| 2027Q3 | 4,88 | 3,91 | 0,07 | -0,00 | 11,34 |
| 2027Q4 | 5,07 | 4,04 | 0,13 | -0,00 | 13,17 |
| 2028Q1 | 5,28 | 4,21 | 0,17 | -0,00 | 15,14 |
| 2028Q2 | 5,55 | 4,44 | 0,21 | -0,00 | 17,21 |
| 2028Q3 | 5,90 | 4,76 | 0,24 | -0,00 | 19,35 |
| 2028Q4 | 6,18 | 5,01 | 0,26 | -0,00 | 21,54 |

*100·log, + = depreciação. As colunas de fundamentos são a contribuição de cada um à variação do BEER desde 2026Q3 (0,90). Selic, inflação, PIB e EUA da casa; transações correntes da edição independente de contas externas; termos de troca parados. A produtividade projetada piorou o BEER fora da amostra e não entra na coluna BEER.*

**Câmbio da casa e câmbio implícito no BEER**

| Trimestre | Casa | BEER com premissas da casa | BEER parado | Com produtividade projetada |
|---|---|---|---|---|
| 2027Q1 | 5,635 | 5,722 | 5,712 | 5,760 |
| 2027Q2 | 5,594 | 5,759 | 5,726 | 5,879 |
| 2027Q3 | 5,554 | 5,798 | 5,728 | 6,023 |
| 2027Q4 | 5,513 | 5,840 | 5,730 | 6,181 |
| 2028Q1 | 5,533 | 5,882 | 5,735 | 6,347 |
| 2028Q2 | 5,553 | 5,924 | 5,744 | 6,518 |
| 2028Q3 | 5,573 | 5,966 | 5,758 | 6,695 |
| 2028Q4 | 5,593 | 6,009 | 5,776 | 6,881 |

*R$/US$, média do trimestre, a partir da PTAX de 31/12/2026. Só conferência: não gera sugestão de tune.*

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

- **Base do QPM**: vintages/2027-01-01-2/base.csv
- **Contas externas**: edição independente do satélite

*FPAS · satélite cambio · só dados públicos.*

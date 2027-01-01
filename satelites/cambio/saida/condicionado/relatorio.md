# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-31 · condicionado (casa: 2027-01-4-gabriel-rega-202701011114.resultado.json) · casa 2027-01-4-gabriel-rega-202701011114.resultado.json; PTAX até 31/12/2026 · gerada em 2027-01-01 13:05 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global? E que trajetória projetar: passeio aleatório, a termo, BEER ou a combinação?

## Destaques

- No 2028Q4, câmbio de 5,59 R$/US$ na casa e de 5,94 no BEER com as premissas dela (5,78 com os fundamentos parados)
- O equilíbrio vai de 0,9 para 7,4 (100·log, + = depreciação); o que mais move: juro real (6,5)
- Sensibilidade: com a produtividade projetada também, o câmbio implícito iria a 6,95
- Conferência de coerência, sem sugestão de tune: projetar os fundamentos não melhorou o BEER fora da amostra

![Câmbio da casa e BEER com as premissas dela](grafico-1.png)

## Resultados

**Câmbio real de equilíbrio com as premissas da casa**

| Trimestre | BEER | Juro real | Ativos externos | Termos de troca | Produtividade (fora do BEER) |
|---|---|---|---|---|---|
| 2027Q1 | 2,30 | 1,43 | -0,04 | -0,00 | 7,82 |
| 2027Q2 | 3,05 | 2,16 | -0,02 | -0,00 | 10,32 |
| 2027Q3 | 2,73 | 1,84 | -0,00 | -0,00 | 12,85 |
| 2027Q4 | 2,90 | 1,98 | 0,02 | -0,00 | 15,30 |
| 2028Q1 | 3,68 | 2,74 | 0,04 | -0,00 | 17,75 |
| 2028Q2 | 4,83 | 3,87 | 0,06 | -0,00 | 20,23 |
| 2028Q3 | 6,26 | 5,29 | 0,07 | -0,00 | 22,74 |
| 2028Q4 | 7,45 | 6,46 | 0,08 | -0,00 | 25,31 |

*100·log, + = depreciação. As colunas de fundamentos são a contribuição de cada um à variação do BEER desde 2026Q3 (0,90). Selic, inflação, PIB e EUA da casa; transações correntes da edição independente de contas externas; termos de troca parados. A produtividade projetada piorou o BEER fora da amostra e não entra na coluna BEER.*

**Câmbio da casa e câmbio implícito no BEER**

| Trimestre | Casa | BEER com premissas da casa | BEER parado | Com produtividade projetada |
|---|---|---|---|---|
| 2027Q1 | 5,635 | 5,720 | 5,712 | 5,758 |
| 2027Q2 | 5,594 | 5,749 | 5,726 | 5,868 |
| 2027Q3 | 5,554 | 5,773 | 5,728 | 6,003 |
| 2027Q4 | 5,513 | 5,792 | 5,730 | 6,154 |
| 2028Q1 | 5,533 | 5,813 | 5,735 | 6,321 |
| 2028Q2 | 5,553 | 5,842 | 5,744 | 6,506 |
| 2028Q3 | 5,573 | 5,885 | 5,758 | 6,716 |
| 2028Q4 | 5,593 | 5,944 | 5,776 | 6,953 |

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

- **Base do QPM**: vintages/2027-01-01-4/base.csv
- **Contas externas**: edição independente do satélite

*FPAS · satélite cambio · só dados públicos.*

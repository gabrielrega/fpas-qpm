# Nowcast do PIB

<span class='sub'>Edição 2026T4-m1 · independente · 2026T4, 1/3 meses · gerada em 2026-12-15 09:41 UTC</span>

> Quanto o PIB cresce no trimestre ainda não divulgado, com os indicadores mensais já disponíveis?

## Destaques

- PIB do 2026T4: +0,17% contra o trimestre anterior (bridge v2), banda de 90% de -0,96 a 1,30
- Equivale a 1,15% contra o mesmo trimestre do ano anterior (índice dessazonalizado); Focus a/a 1,00% (sem ajuste)
- Informação: 1 de 3 meses do trimestre

![PIB QoQ: realizado e previsto (bridge v2, m = 1)](grafico-1.png)

## Resultados

**Nowcast por modelo**

| Modelo | QoQ (%) | Banda de 90% | RMSE |
|---|---|---|---|
| AR(1) | 0,52 | -0,93 a 1,97 | 0,88 |
| IBC-Br | 0,27 | -0,90 a 1,43 | 0,71 |
| bridge v1 | 0,20 | -0,95 a 1,34 | 0,70 |
| bridge v2 ★ | 0,17 | -0,96 a 1,30 | 0,69 |

*Trimestre-alvo 2026T4; 1/3 meses de informação.*

**Indicadores no trimestre-alvo**

| Indicador | QoQ (%) | Meses divulgados |
|---|---|---|
| IBC | 0,12 | 1,00 |
| PIM | -1,06 | 1,00 |
| PMC | 0,61 | 1,00 |

*Variação da média trimestral; meses que faltam completados por AR mensal.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| DLA_GDP | 2026Q4 | 0,68 | -3,79 a 5,30 | QoQ +0.17%; IBC 1/3, PIM 1/3, PMC 1/3 |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: o modelo preferido tem RMSE ex-COVID menor ou igual ao do AR(1) no conjunto de informação atual

**Avaliação fora da amostra**

| Modelo | RMSE m = 1 | RMSE m = 3 | DM vs AR(1) | p |
|---|---|---|---|---|
| AR(1) | 0,88 | 0,88 | – | – |
| IBC-Br | 0,71 | 0,47 | -1,51 | 0,14 |
| bridge v1 | 0,70 | 0,48 | -1,88 | 0,06 |
| bridge v2 (preferido) | 0,69 | 0,47 | -1,99 | 0,05 |

*Pseudo-OOS por meses de informação, ex-COVID. DM negativo: melhor que o AR(1).*

## Método

Bridge equations para o PIB trimestral dessazonalizado (variação contra o trimestre anterior)
com IBC-Br, produção industrial (PIM) e vendas no varejo (PMC), todos dessazonalizados, em
variação das médias trimestrais. Os meses que faltam no trimestre-alvo (ragged edge) são
completados por um AR(p) mensal, com p ≤ 4 escolhido por AIC e sem os meses da COVID. Quatro
modelos: AR(1), IBC-Br, bridge v1 (três indicadores) e bridge v2 (com o PIB defasado e dummies de
COVID). Avaliação pseudo-fora da amostra por meses de informação (1, 2 ou 3 meses do trimestre) e
teste de Diebold-Mariano contra o AR(1). O preferido é o de menor RMSE ex-COVID no conjunto de
informação atual. Não depende da projeção da casa; não tem modo condicionado.

## Fontes

- **SGS 22109**: BCB SGS 22109
- **SGS 24364**: BCB SGS 24364
- **SGS 28503**: BCB SGS 28503
- **SGS 28473**: BCB SGS 28473

*FPAS · satélite pib · só dados públicos.*

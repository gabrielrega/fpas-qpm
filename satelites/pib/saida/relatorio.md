# Nowcast do PIB

<span class='sub'>Edição 2026T4-m1 · independente · 2026T4, 1/3 meses · gerada em 2027-01-01 12:35 UTC</span>

> Quanto o PIB cresce no trimestre ainda não divulgado, com os indicadores mensais já disponíveis?

## Destaques

- PIB do 2026T4: +0,20% contra o trimestre anterior (Fatores), banda de 90% de -0,85 a 1,25
- Equivale a 1,18% contra o mesmo trimestre do ano anterior (índice dessazonalizado); Focus a/a 0,90% (sem ajuste)
- Informação: 1 de 3 meses do trimestre
- Trimestre seguinte (2027T1): +0,32% (AR(1) a partir do nowcast)
- IMFNow: +0,57% no 2026T4

![PIB QoQ: realizado e previsto (Fatores, m = 1)](grafico-1.png)

## Resultados

**Nowcast por modelo**

| Modelo | QoQ (%) | Banda de 90% | RMSE |
|---|---|---|---|
| AR(1) | 0,52 | -0,93 a 1,97 | 0,88 |
| IBC-Br | 0,27 | -0,90 a 1,43 | 0,71 |
| bridge v1 | 0,20 | -0,95 a 1,34 | 0,70 |
| bridge v2 | 0,17 | -0,96 a 1,30 | 0,69 |
| Fatores ★ | 0,20 | -0,85 a 1,25 | 0,64 |
| IMFNow (normalized_Cubist) | 0,57 | -0,21 a 1,35 | 0,67 |

*Trimestre-alvo 2026T4; 1/3 meses de informação.*

**Trimestre seguinte (t+1)**

| Trimestre | QoQ (%) | Banda de 90% | RMSE | RMSE do AR(1) em 2 passos |
|---|---|---|---|---|
| 2027T1 | 0,32 | -1,10 a 1,73 | 0,86 | 0,87 |

*AR(1) do PIB alimentado pelo nowcast (Fatores); pseudo-OOS desde 2012, ex-COVID, 48 trimestres.*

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
| DLA_GDP | 2026Q4 | 0,80 | -3,36 a 5,09 | QoQ +0.20%; IBC 1/3, PIM 1/3, PMC 1/3 |
| DLA_GDP | 2027Q1 | 1,29 | -4,33 a 7,10 | QoQ +0.32%; RMSE 0.86 |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: o modelo preferido tem RMSE ex-COVID menor ou igual ao do AR(1) no conjunto de informação atual

**Avaliação fora da amostra**

| Modelo | RMSE m = 1 | RMSE m = 3 | DM vs AR(1) | p |
|---|---|---|---|---|
| AR(1) | 0,88 | 0,88 | – | – |
| IBC-Br | 0,71 | 0,47 | -1,51 | 0,14 |
| bridge v1 | 0,70 | 0,48 | -1,88 | 0,06 |
| bridge v2 | 0,69 | 0,47 | -1,99 | 0,05 |
| Fatores (preferido) | 0,64 | 0,46 | -2,33 | 0,02 |
| IMFNow (normalized_Cubist) | 0,67 | 0,45 | -2,10 | 0,04 |

*Pseudo-OOS por meses de informação, ex-COVID. DM negativo: melhor que o AR(1). Fatores contra as bridges, p com m = 1: IBC-Br 0,06; bridge v1 0,01; bridge v2 0,01. IMFNow nos 61 trimestres em comum, com hiperparâmetros calibrados na amostra completa (favorece o IMFNow).*

## Método

Bridge equations para o PIB trimestral dessazonalizado (variação contra o trimestre anterior)
com IBC-Br, produção industrial (PIM) e vendas no varejo (PMC), todos dessazonalizados, em
variação das médias trimestrais. Os meses que faltam no trimestre-alvo (ragged edge) são
completados por um AR(p) mensal, com p ≤ 4 escolhido por AIC e sem os meses da COVID. Quatro
modelos: AR(1), IBC-Br, bridge v1 (três indicadores) e bridge v2 (com o PIB defasado e dummies de
COVID). Avaliação pseudo-fora da amostra por meses de informação (1, 2 ou 3 meses do trimestre) e
teste de Diebold-Mariano contra o AR(1). 

Modelo de fatores: um fator mensal comum aos três indicadores e ao PIB trimestral (frequência mista,
Mariano e Murasawa), que trata os meses ausentes pelo filtro de Kalman, reestimado uma vez por ano na
avaliação (ADR 0070).

O preferido é o de menor RMSE ex-COVID no conjunto de informação atual, entre os cinco. Não depende da projeção da casa; não tem modo condicionado.

Segunda variante: o IMFNow (FMI, WP/26/240), um conjunto de modelos de aprendizado de máquina e
fatores calibrado com os mesmos indicadores no repositório público gabrielrega/imfnow-teste, entra
como comparação no nowcast e na avaliação (nos trimestres em comum, contra o AR(1)); como os
hiperparâmetros dele são calibrados na amostra completa, não é escolhido sozinho como preferido. O
trimestre seguinte ao alvo (t+1) sai de um AR(1) do PIB alimentado pelo nowcast, avaliado contra o
AR(1) em dois passos.

## Fontes

- **SGS 22109**: BCB SGS 22109
- **SGS 24364**: BCB SGS 24364
- **SGS 28503**: BCB SGS 28503
- **SGS 28473**: BCB SGS 28473
- **IMFNow**: cópia local de gabrielrega/imfnow-teste/rodada-bridge-48972683108 (download falhou: falha ao baixar https://api.github.com/repos/gabrielrega/imfnow-teste/git/trees/resultados?recursive=1: HTTP Error 403: rate limit exceeded)

*FPAS · satélite pib · só dados públicos.*

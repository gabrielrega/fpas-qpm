# Risco de recessão

<span class='sub'>Edição 2026Q4 · independente · dados até 2026Q4 · gerada em 2026-12-17 13:59 UTC</span>

> Qual a chance de o Brasil estar em recessão no próximo trimestre e nos próximos quatro?

## Destaques

- Chance de recessão no trimestre seguinte: 14% (frequência histórica 18%), com dados de 2026Q3
- Chance de recessão em algum dos 4 trimestres seguintes: 30% (frequência histórica 33%), com dados de 2026Q4

![Probabilidade de recessão em 4 trimestres, na hora](grafico-1.png)

*Probabilidade estimada em cada origem só com o que se sabia.*

## Resultados

**Probabilidade de recessão**

| Evento | Com dados de | Probabilidade (%) | Frequência histórica (%) |
|---|---|---|---|
| Recessão no trimestre seguinte | 2026Q3 | 14 | 18 |
| Recessão em algum dos 4 trimestres seguintes | 2026Q4 | 30 | 33 |

*Logits estimados com as recessões do Codace desde 1999.*

**Coeficientes dos logits**

| Horizonte | Termo | Coeficiente |
|---|---|---|
| 1 trimestre | const | -1,129 |
| 1 trimestre | pib | -0,240 |
| 1 trimestre | confianca | -0,042 |
| 4 trimestres | const | -0,661 |
| 4 trimestres | confianca | -0,051 |

*pib: crescimento em 4 trimestres, %; confianca: 100·Δ4 log da confiança do consumidor.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se o escore de Brier dos dois logits fica abaixo do da frequência histórica de recessões, fora da amostra

**Avaliação fora da amostra**

| Horizonte | Brier do modelo | Brier da frequência | Origens | Origens com recessão à frente |
|---|---|---|---|---|
| 1 trimestre | 0,13 | 0,18 | 58,00 | 13,00 |
| 4 trimestres | 0,22 | 0,24 | 55,00 | 19,00 |

*Origens trimestrais desde 2012Q1; logit reestimado só com os alvos já conhecidos. Com tão poucas recessões, o ganho é modesto e incerto.*

## Método

Recessões pela datação do Codace (FGV) desde 1999: 2001, 2003, 2008–09, 2014–16 e 2020. Alvos: o
trimestre seguinte em recessão e algum dos quatro trimestres seguintes em recessão.

Logits com poucos regressores, para cinco recessões: no trimestre seguinte, o crescimento do PIB em
4 trimestres e a variação em 4 trimestres da confiança do consumidor (Fecomercio-SP); nos quatro
trimestres, só a confiança. Avaliação fora da amostra desde 2012, com os alvos já conhecidos em
cada origem, pelo escore de Brier contra a frequência histórica. Curva de juros, Selic, confiança
da indústria e veículos foram testados e não ajudaram (ADR 0052).

## Fontes

- **SGS 22109**: BCB SGS 22109
- **SGS 4393**: BCB SGS 4393
- **SGS 4189**: BCB SGS 4189

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| pib | 2026-07-01 | 111 |
| confianca | 2026-10-01 | 107 |
| dselic | 2026-10-01 | 112 |

*FPAS · satélite recessao · só dados públicos.*

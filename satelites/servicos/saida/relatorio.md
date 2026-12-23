# Serviços e salários

<span class='sub'>Edição 2026-11 · independente · IPCA até 2026-11 · gerada em 2026-12-23 21:16 UTC</span>

> Quanto o mercado de trabalho, os salários e a inércia sustentam a inflação de serviços?

## Destaques

- Serviços: 3,3% a.a. em 2026Q4 e 6,2% na média dos três trimestres seguintes
- Serviços em 4 trimestres a 6,0%, com rendimento nominal a 7,6% (2026Q3)
- Desocupação de 5,3% em 2026Q3, 2,1 p.p. abaixo da média de 5 anos

![Serviços, tri anualizado e dessazonalizado](grafico-1.png)

*Faixa de 90% pelo erro fora da amostra.*

![Serviços, rendimento e desocupação](grafico-2.png)

*Rendimento habitual da PNAD Contínua vezes o IPCA; fora da equação, porque a série começa em 2012.*

## Resultados

**Serviços: projeção**

| Trimestre | Projeção | Faixa de 90%: de | até | Satélite de IPCA | Núcleo com este grupo | Núcleo no satélite de IPCA |
|---|---|---|---|---|---|---|
| 2026Q4 | 3,3 | 2,0 | 4,7 | 3,1 | 1,5 | 1,4 |
| 2027Q1 | 6,6 | 4,0 | 9,2 | 7,2 | 4,3 | 4,6 |
| 2027Q2 | 6,2 | 3,3 | 9,0 | 6,5 | 5,0 | 5,1 |
| 2027Q3 | 5,9 | 2,8 | 9,0 | 5,8 | 4,8 | 4,7 |

*Tri anualizado e dessazonalizado, %. 2026Q4 com 2 de 3 meses divulgados. Média da curva de Phillips e dos serviços do satélite de IPCA.*

**As duas projeções**

| Trimestre | Curva de Phillips (%) | Satélite de IPCA (%) |
|---|---|---|
| 2026Q4 | 6,0 | 4,5 |
| 2027Q1 | 6,1 | 7,2 |
| 2027Q2 | 5,9 | 6,5 |
| 2027Q3 | 6,0 | 5,8 |

*No trimestre em curso, as duas partem do último trimestre completo; depois, o satélite de IPCA é o da última edição. RMSE da curva sozinha em 1, 2 e 4 trimestres: 1,61, 1,71, 2,02 p.p.*

**O que move os serviços**

| Explicativa | Último valor | Coeficiente |
|---|---|---|
| Serviços em 4 trimestres (%) | 5,98 | 0,56 |
| IPCA esperado em 12 meses (%) | 4,37 | 0,39 |
| IGP-M em 12 meses (%) | 3,35 | 0,16 |
| Desocupação menos a média de 5 anos (p.p.) | -2,08 | -0,27 |
| Salário mínimo em 4 trimestres (%) | 6,56 | 0,02 |

*Inércia de um trimestre: −0,10. Explicativas paradas no último valor na projeção.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| DLA_CPIX | 2026Q4 | 1,51 | 0,66 a 2,36 | serviços a 3,3%; o outro grupo do satélite de IPCA |
| DLA_CPIX | 2027Q1 | 4,26 | 2,64 a 5,88 | serviços a 6,6%; o outro grupo do satélite de IPCA |
| DLA_CPIX | 2027Q2 | 4,95 | 3,17 a 6,73 | serviços a 6,2%; o outro grupo do satélite de IPCA |
| DLA_CPIX | 2027Q3 | 4,79 | 2,85 a 6,74 | serviços a 5,9%; o outro grupo do satélite de IPCA |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se erra menos que o AR(1) e que o satélite de IPCA nos serviços, 1 e 2 trimestres à frente, fora da amostra

**Avaliação fora da amostra**

| Trimestres à frente | RMSE modelo | RMSE AR(1) | RMSE satélite de IPCA | p contra o AR(1) | p contra o de IPCA | Origens |
|---|---|---|---|---|---|---|
| 1 | 1,44 | 2,00 | 1,57 | 0,00 | 0,25 | 51 |
| 2 | 1,58 | 2,24 | 1,74 | 0,01 | 0,28 | 50 |
| 4 | 1,89 | 2,39 | 2,10 | 0,26 | 0,32 | 48 |

*Tri anualizado e dessazonalizado; origens no fim de cada trimestre, sem alvos em 2020–21, com os dados finais. Modelo: a média das duas projeções.*

## Método

Curva de Phillips dos serviços (IPCA, SGS 10844), tri anualizados e dessazonalizados, por MQO sem
2020–21: a própria defasagem, a média de 4 trimestres, o IPCA esperado para 12 meses no Focus, o
IGP-M em 12 meses, a desocupação menos a média de 5 anos e o salário mínimo em 4 trimestres. A
projeção é a média simples dessa equação com os serviços do satélite de IPCA. No trimestre em curso,
os meses divulgados substituem a projeção.

O rendimento da PNAD Contínua aparece como contexto: a série começa em 2012 e piorou a previsão.
Avaliação fora da amostra desde 2011T4, no fim de cada trimestre, contra o AR(1) e contra o satélite
de IPCA (ADR 0067).

## Fontes

- **IPCA alimentação no domicílio**: BCB SGS 27864
- **IPCA bens industriais**: BCB SGS 27863
- **IPCA serviços**: BCB SGS 10844
- **IPCA administrados**: BCB SGS 4449
- **igpm**: BCB SGS 189
- **minimo**: BCB SGS 1619
- **desocupacao**: BCB SGS 24369
- **rendimento**: BCB SGS 24382
- **ipca**: BCB SGS 433
- **Focus**: BCB Focus (Olinda), IPCA 12 meses

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| alim | 2026-11-01 | 275 |
| ind | 2026-11-01 | 275 |
| serv | 2026-11-01 | 275 |
| adm | 2026-11-01 | 275 |
| igpm | 2026-11-01 | 299 |
| minimo | 2026-12-01 | 300 |
| desocupacao | 2026-10-01 | 176 |
| rendimento | 2026-10-01 | 176 |
| ipca | 2026-11-01 | 299 |
| focus12 | 2026-12-01 | 301 |

*FPAS · satélite servicos · só dados públicos.*

# Alimentos

<span class='sub'>Edição 2026-11 · independente · IPCA até 2026-11 · gerada em 2026-12-23 21:39 UTC</span>

> Quanto as commodities agrícolas em reais devem pesar na alimentação no domicílio?

## Destaques

- Alimentação no domicílio: 15,0% a.a. em 2026Q4 e 5,8% na média dos três trimestres seguintes
- Commodities agrícolas em reais: +5,9% em 3 meses e +10,3% em 12 meses, até 11/2026
- Safra das lavouras de mesa: −6,6% sobre o ano anterior no LSPA de 2026-11

![Alimentação no domicílio, tri anualizado e dessazonalizado](grafico-1.png)

*Faixa de 90% pelo erro fora da amostra.*

![IC-Br agropecuária em reais](grafico-2.png)

## Resultados

**Alimentação no domicílio: projeção**

| Trimestre | Projeção | Faixa de 90%: de | até | Satélite de IPCA | Não-núcleo com este grupo | Não-núcleo no satélite de IPCA |
|---|---|---|---|---|---|---|
| 2026Q4 | 15,0 | 8,0 | 22,1 | 16,6 | 5,7 | 6,3 |
| 2027Q1 | 6,4 | -6,8 | 19,5 | 7,1 | 7,3 | 7,5 |
| 2027Q2 | 5,7 | -7,6 | 18,9 | 6,1 | 5,5 | 5,6 |
| 2027Q3 | 5,3 | -8,0 | 18,7 | 6,8 | 5,2 | 5,7 |

*Tri anualizado e dessazonalizado, %. 2026Q4 com 2 de 3 meses divulgados. Repasse das commodities: +0,21 p.p. por p.p. somado em três trimestres; IC-Br parado no último mês.*

**Produção das lavouras de mesa**

| Lavoura | Variação no ano (%) |
|---|---|
| Trigo | -34,5 |
| Batata, 3ª safra | -16,0 |
| Arroz | -10,9 |
| Feijão, 1ª safra | -7,3 |
| Batata, 2ª safra | -7,0 |
| Feijão, 2ª safra | -5,7 |
| Laranja | -5,5 |
| Tomate | -5,2 |
| Mandioca | 0,3 |
| Banana | 0,3 |
| Batata, 1ª safra | 0,8 |
| Feijão, 3ª safra | 4,6 |

*LSPA de 2026-11. Contexto: não entra na equação, porque não melhorou a previsão.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| DLA_CPIN | 2026Q4 | 5,73 | 3,09 a 8,37 | alimentação no domicílio a 15,0%; o outro grupo do satélite de IPCA |
| DLA_CPIN | 2027Q1 | 7,25 | 2,35 a 12,15 | alimentação no domicílio a 6,4%; o outro grupo do satélite de IPCA |
| DLA_CPIN | 2027Q2 | 5,48 | 0,54 a 10,43 | alimentação no domicílio a 5,7%; o outro grupo do satélite de IPCA |
| DLA_CPIN | 2027Q3 | 5,17 | 0,18 a 10,16 | alimentação no domicílio a 5,3%; o outro grupo do satélite de IPCA |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se erra menos que o AR(1) e que o satélite de IPCA na alimentação no domicílio, 1 e 2 trimestres à frente, fora da amostra

**Avaliação fora da amostra**

| Trimestres à frente | RMSE modelo | RMSE AR(1) | RMSE satélite de IPCA | p contra o AR(1) | p contra o de IPCA | Origens |
|---|---|---|---|---|---|---|
| 1 | 7,45 | 7,86 | 8,65 | 0,03 | 0,12 | 51 |
| 2 | 7,97 | 8,27 | 8,87 | 0,19 | 0,03 | 50 |
| 4 | 8,12 | 8,16 | 8,76 | 0,84 | 0,07 | 48 |

*Tri anualizado e dessazonalizado; origens no fim de cada trimestre, sem alvos em 2020–21, com os dados finais.*

## Método

Alimentação no domicílio (IPCA, SGS 27864), tri anualizada e dessazonalizada, por MQO na própria
defasagem e na variação do IC-Br agropecuária em reais no trimestre e nos dois anteriores, sem
2020–21. Na projeção, o IC-Br fica parado no último mês observado; o carrego para a média do
trimestre seguinte entra na conta. No trimestre em curso, os meses divulgados substituem a projeção.

Avaliação fora da amostra desde 2011T4, no fim de cada trimestre, contra o AR(1) e contra o mesmo
grupo no satélite de IPCA. O LSPA foi testado e não melhorou a previsão: a produção das lavouras de
mesa aparece só como contexto (ADR 0067).

## Fontes

- **IPCA alimentação no domicílio**: BCB SGS 27864
- **IPCA bens industriais**: BCB SGS 27863
- **IPCA serviços**: BCB SGS 10844
- **IPCA administrados**: BCB SGS 4449
- **IC-Br agropecuária**: BCB SGS 27575

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| alim | 2026-11-01 | 275 |
| ind | 2026-11-01 | 275 |
| serv | 2026-11-01 | 275 |
| adm | 2026-11-01 | 275 |
| icbr_agro | 2026-11-01 | 275 |

*FPAS · satélite alimentos · só dados públicos.*

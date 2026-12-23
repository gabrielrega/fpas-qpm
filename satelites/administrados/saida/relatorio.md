# Administrados

<span class='sub'>Edição 2026-11 · independente · IPCA até 2026-11 · gerada em 2026-12-23 21:23 UTC</span>

> O que os reajustes já publicados dizem dos preços administrados?

## Destaques

- Administrados: 0,5% a.a. em 2026Q4 e 5,1% na média dos três trimestres seguintes
- Administrados: +4,1% em 2026 e +5,1% em 2027
- Em 2026-12: energia elétrica +0,0%, gasolina −0,7%

![Administrados, tri anualizado e dessazonalizado](grafico-1.png)

*Faixa de 90% pelo erro fora da amostra.*

![Administrados em 12 meses](grafico-2.png)

## Resultados

**Administrados: projeção**

| Trimestre | Projeção | Faixa de 90%: de | até | Satélite de IPCA | Não-núcleo com este grupo | Não-núcleo no satélite de IPCA |
|---|---|---|---|---|---|---|
| 2026Q4 | 0,5 | -7,5 | 8,6 | -0,5 | 6,9 | 6,3 |
| 2027Q1 | 3,3 | -8,0 | 14,6 | 3,5 | 7,4 | 7,5 |
| 2027Q2 | 6,6 | -5,2 | 18,3 | 5,4 | 6,4 | 5,6 |
| 2027Q3 | 5,3 | -6,8 | 17,5 | 5,1 | 5,9 | 5,7 |

*Tri anualizado e dessazonalizado, %. 2026Q4 com 2 de 3 meses divulgados. Soma dos itens com reajuste conhecido.*

**Administrados por item**

| Item | Peso no IPCA (%) | 2026-12 (%) | 2027-01 (%) | 2027-02 (%) | 2026 (%) | 2027 (%) |
|---|---|---|---|---|---|---|
| Água e esgoto | 1,85 | 0,73 | 1,19 | 0,52 | 3,85 | 6,53 |
| Óleo diesel | 0,26 | -0,55 | 0,30 | 0,30 | 16,78 | 3,66 |
| Emplacamento e licença | 2,56 | 0,71 | 0,65 | 0,65 | -0,10 | 8,42 |
| Energia elétrica | 4,18 | 0,02 | -0,19 | -0,49 | 5,01 | 5,04 |
| Produtos farmacêuticos | 3,45 | 0,22 | 0,38 | 0,37 | 3,16 | 4,76 |
| Gasolina | 5,11 | -0,66 | 0,30 | 0,30 | 3,59 | 3,66 |
| Gás de botijão | 1,25 | -0,07 | -0,23 | 0,07 | 4,70 | 2,81 |
| Ônibus intermunicipal | 0,42 | 0,24 | 1,94 | 1,06 | 6,74 | 6,53 |
| Ônibus urbano | 1,10 | -0,78 | 1,84 | 1,39 | 6,76 | 2,91 |
| Plano de saúde | 4,16 | 0,42 | 0,42 | 0,42 | 5,45 | 5,16 |
| Demais administrados | 1,66 | 1,30 | 1,19 | 0,50 | 4,17 | 6,95 |
| Administrados | 26,00 | 0,14 | 0,47 | 0,31 | 4,06 | 5,13 |

*Variação no mês e dezembro sobre dezembro, com o realizado e a projeção.*

**Teto da ANS para planos individuais**

| Ano (maio a abril) | Reajuste (%) |
|---|---|
| 2022 | 15,50 |
| 2023 | 9,63 |
| 2024 | 6,91 |
| 2025 | 6,06 |
| 2026 | 5,11 |

*Contexto: o IBGE dilui o reajuste em parcelas mensais, e a maioria dos planos é coletiva.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| DLA_CPIN | 2026Q4 | 6,93 | 1,88 a 11,97 | administrados a 0,5%; o outro grupo do satélite de IPCA |
| DLA_CPIN | 2027Q1 | 7,41 | 0,32 a 14,50 | administrados a 3,3%; o outro grupo do satélite de IPCA |
| DLA_CPIN | 2027Q2 | 6,38 | -0,96 a 13,73 | administrados a 6,6%; o outro grupo do satélite de IPCA |
| DLA_CPIN | 2027Q3 | 5,87 | -1,73 a 13,47 | administrados a 5,3%; o outro grupo do satélite de IPCA |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se erra menos que o AR(1) e que o satélite de IPCA nos administrados, 1 e 2 trimestres à frente, fora da amostra

**Avaliação fora da amostra**

| Trimestres à frente | RMSE modelo | RMSE AR(1) | RMSE satélite de IPCA | p contra o AR(1) | p contra o de IPCA | Origens |
|---|---|---|---|---|---|---|
| 1 | 8,48 | 8,83 | 9,86 | 0,54 | 0,10 | 39 |
| 2 | 6,88 | 7,42 | 7,74 | 0,35 | 0,09 | 38 |
| 4 | 7,38 | 7,40 | 7,70 | 0,92 | 0,42 | 36 |

*Tri anualizado e dessazonalizado; origens no fim de cada trimestre, sem alvos em 2020–21, com os dados finais. Origens desde 2014T4, com o que se sabia de bandeira e preço de produtor.*

## Método

Soma, com os pesos do último IPCA, de dez itens (cerca de 24% do IPCA) e do resto do grupo (SGS 4449):
energia elétrica pela média do mês, pela bandeira tarifária e pela devolução do bônus de Itaipu;
gasolina e diesel pelo preço semanal de produtor da ANP e, depois do primeiro mês, 0,3% ao mês; plano
de saúde pela última variação, porque o IBGE dilui o reajuste da ANS em parcelas mensais; produtos
farmacêuticos pela média do mesmo mês em 3 anos; botijão, água e esgoto, ônibus, emplacamento e demais
pela média do mesmo mês em 5 anos.

Avaliação fora da amostra desde 2014T4, no fim de cada trimestre, com o que se sabia de bandeira e de
preço de produtor, contra o AR(1) e contra o satélite de IPCA (ADR 0067). Mudanças de ICMS e de
tributos federais, como em 2022, não são previstas.

## Fontes

- **IPCA alimentação no domicílio**: BCB SGS 27864
- **IPCA bens industriais**: BCB SGS 27863
- **IPCA serviços**: BCB SGS 10844
- **IPCA administrados**: BCB SGS 4449
- **IPCA 2938 v63**: IBGE SIDRA 2938, cópia local até 201112 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/2938/n1/all/v/63/p/all/c315/7657,7659,7482,7485,7696,7662,7451,7628,7631,7642: HTTP Error 403: Forbidden)
- **IPCA 1419 v63**: IBGE SIDRA 1419, cópia local até 201912 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/1419/n1/all/v/63/p/all/c315/7657,7659,7482,7485,7696,7662,7451,7628,7631,7642: HTTP Error 403: Forbidden)
- **IPCA 7060 v63**: IBGE SIDRA 7060, cópia local até 202611 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/63/p/all/c315/7657,7659,7482,7485,7696,7662,7451,7628,7631,7642: HTTP Error 403: Forbidden)
- **IPCA 2938 v66**: IBGE SIDRA 2938, cópia local até 201112 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/2938/n1/all/v/66/p/all/c315/7657,7659,7482,7485,7696,7662,7451,7628,7631,7642: HTTP Error 403: Forbidden)
- **IPCA 1419 v66**: IBGE SIDRA 1419, cópia local até 201912 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/1419/n1/all/v/66/p/all/c315/7657,7659,7482,7485,7696,7662,7451,7628,7631,7642: HTTP Error 403: Forbidden)
- **IPCA 7060 v66**: IBGE SIDRA 7060, cópia local até 202611 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/66/p/all/c315/7657,7659,7482,7485,7696,7662,7451,7628,7631,7642: HTTP Error 403: Forbidden)
- **EAR**: ONS, EAR diária por subsistema
- **Preço de produtor, gasolina**: ANP, preços médios ponderados de produtores e importadores, cópia local até 07/12/2026 (download falhou: falha ao baixar https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/ppidp/precos-medios-ponderados-semanais-2013.xls: <urlopen error [Errno 101] Network is unreachable>)
- **Preço de produtor, diesel**: ANP, preços médios ponderados de produtores e importadores, cópia local até 07/12/2026 (download falhou: falha ao baixar https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/ppidp/precos-medios-ponderados-semanais-2013.xls: <urlopen error [Errno 101] Network is unreachable>)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| alim | 2026-11-01 | 275 |
| ind | 2026-11-01 | 275 |
| serv | 2026-11-01 | 275 |
| adm | 2026-11-01 | 275 |
| gasolina | 2026-11-01 | 245 |
| diesel | 2026-11-01 | 245 |
| glp | 2026-11-01 | 245 |
| energia | 2026-11-01 | 245 |
| plano | 2026-11-01 | 245 |
| farmaceuticos | 2026-11-01 | 245 |
| agua | 2026-11-01 | 245 |
| onibus | 2026-11-01 | 245 |
| intermunicipal | 2026-11-01 | 245 |
| emplacamento | 2026-11-01 | 245 |

*FPAS · satélite administrados · só dados públicos.*

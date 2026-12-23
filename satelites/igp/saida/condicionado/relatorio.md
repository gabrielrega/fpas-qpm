# Commodities e IGPs

<span class='sub'>Edição 2026-11 · condicionado (casa: 2026-12-gabriel-rega-202612171444.resultado.json) · IGP-M até 11/2026 · gerada em 2026-12-23 21:53 UTC</span>

> Para onde vão as commodities e o IGP-M, que indexa aluguéis e contratos?

## Destaques

- IGP-M de 1,24% em 11/2026, 6,26% em 12 meses; IC-Br 15,6% em 12 meses em reais e 9,0% em dólares
- IGP-M de 7,20% em 2026 (Focus 6,77%)
- IGP-M de 3,59% em 2027 (Focus 4,73%)
- Condicionado ao câmbio e ao IPCA da projeção da casa (2026-12-gabriel-rega-202612171444.resultado.json).

![IGP-M e commodities em 12 meses](grafico-1.png)

*Variação em 12 meses.*

![IGP-M em 12 meses: realizado e projeção](grafico-2.png)

*Faixa típica de erro em 12 meses: ±9,0 p.p. (90%).*

## Resultados

**IGP-M no ano**

| Ano | Projeção | Focus |
|---|---|---|
| 2026 | 7,20 | 6,77 |
| 2027 | 3,59 | 4,73 |

*Dezembro sobre dezembro, %.*

**IGP-M mensal e premissas**

| Mês | IGP-M (%) | IPCA (%) | Câmbio (R$/US$) |
|---|---|---|---|
| 2026-12 | 0,87 | 0,28 | 5,65 |
| 2027-01 | 0,57 | 0,47 | 5,63 |
| 2027-02 | 0,43 | 0,47 | 5,61 |
| 2027-03 | 0,40 | 0,47 | 5,62 |
| 2027-04 | 0,33 | 0,33 | 5,64 |
| 2027-05 | 0,30 | 0,33 | 5,65 |
| 2027-06 | 0,28 | 0,33 | 5,66 |
| 2027-07 | 0,24 | 0,28 | 5,67 |
| 2027-08 | 0,22 | 0,28 | 5,68 |
| 2027-09 | 0,21 | 0,28 | 5,69 |
| 2027-10 | 0,19 | 0,26 | 5,69 |
| 2027-11 | 0,19 | 0,26 | 5,70 |
| 2027-12 | 0,18 | 0,26 | 5,71 |
| 2028-01 | 0,21 | 0,30 | 5,72 |

*IC-Br em dólares parado; câmbio e IPCA da casa.*

**Commodities (IC-Br)**

| Índice | Nível (reais) | 12 meses em reais (%) | 12 meses em dólares (%) | 3 meses em dólares (%) |
|---|---|---|---|---|
| IC-Br total | 478,7 | 15,6 | 9,0 | -4,5 |
| Agropecuária | 480,2 | 10,3 | 4,0 | -3,7 |
| Metal | 709,3 | 18,1 | 11,3 | -15,1 |
| Energia | 233,0 | 30,4 | 22,9 | 8,2 |

*Em dólares: índice em reais dividido pela PTAX média do mês.*

**Preços ao produtor por categoria (IPP)**

| Categoria | 2026-10 (%) | 3 meses (%) | 12 meses (%) |
|---|---|---|---|
| Indústria geral | 0,98 | 2,87 | 5,84 |
| Bens intermediários | 0,95 | 2,84 | 6,49 |
| Bens de capital | 0,28 | 0,68 | 3,98 |
| Bens de consumo duráveis | 0,04 | 0,25 | 1,25 |
| Bens de consumo semi e não duráveis | 1,38 | 3,99 | 6,11 |

*IBGE, porta da fábrica, sem impostos e fretes; não dessazonalizado. Acompanhamento: não melhora a previsão dos bens industriais do IPCA.*

**Ponte do IGP-M**

| Coeficiente | Valor |
|---|---|
| Constante | -0,064 |
| IGP-M do mês anterior | 0,441 |
| IC-Br em reais no mês | 0,035 |
| IC-Br em reais no mês anterior | 0,060 |
| IPCA do mês | 0,593 |
| Repasse de longo prazo do IC-Br | 0,169 |

*MQO mensal desde 2005, sem 2020–21.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se a ponte do IGP-M, com as premissas da hora, erra menos que o passeio aleatório em 12 meses fora da amostra

**Avaliação fora da amostra**

| Projeção | RMSE (p.p.) | Origens |
|---|---|---|
| Ponte (premissas da hora) | 5,47 | 133,00 |
| Passeio aleatório | 7,60 | 133,00 |
| Focus 12 meses | 4,66 | 133,00 |

*Origens mensais desde 2012, sem alvos que passem por 2020–21. A ponte usa só o que se sabia na origem (IC-Br em reais parado, IPCA dos últimos 12 meses). O Focus erra menos: o valor do satélite é a coerência com o câmbio e o IPCA do cenário, não bater o consenso.*

## Método

Commodities: Índice de Commodities Brasil (IC-Br) do BCB, total e por grupo (agropecuária, metal,
energia), em reais e em dólares (dividido pela PTAX média do mês).

IGP-M: ponte mensal por MQO desde 2005 (sem 2020–21) com o IGP-M do mês anterior, a variação do
IC-Br em reais no mês e no anterior e o IPCA do mês. Projeção com o IC-Br em dólares parado
(passeio aleatório nos preços das commodities) e o câmbio e o IPCA das medianas do Focus (modo
independente) ou da projeção da casa (condicionado).

Preços ao produtor: IPP do IBGE por categoria econômica (bens intermediários, de capital e de consumo),
no lugar do IPA por estágio, que a FGV não publica em série aberta. É acompanhamento (ADR 0071).

## Fontes

- **igpm**: BCB SGS 189
- **ipa**: BCB SGS 225
- **icbr**: BCB SGS 27574
- **agro**: BCB SGS 27575
- **metal**: BCB SGS 27576
- **energia**: BCB SGS 27577
- **icbr_usd**: BCB SGS 29042
- **ipca**: BCB SGS 433
- **ptax**: BCB SGS 3698
- **focus**: BCB Focus (Olinda), 2026-12-18
- **IPP por categoria**: IBGE SIDRA 6904, cópia local até 202610 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/6904/n1/all/v/10008/p/all/c543/33586,33585,33583,33580,33579: HTTP Error 403: Forbidden)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| igpm | 2026-11-01 | 323 |
| ipa | 2026-11-01 | 323 |
| icbr | 2026-11-01 | 323 |
| agro | 2026-11-01 | 323 |
| metal | 2026-11-01 | 323 |
| energia | 2026-11-01 | 323 |
| icbr_usd | 2026-11-01 | 323 |
| ipca | 2026-11-01 | 323 |
| ptax | 2026-11-01 | 323 |

*FPAS · satélite igp · só dados públicos.*

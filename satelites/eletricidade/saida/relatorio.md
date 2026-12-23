# Eletricidade e hidrologia

<span class='sub'>Edição 2026-12-22 · independente · EAR até 22/12/2026 · gerada em 2026-12-23 15:14 UTC</span>

> Como estão os reservatórios e quanto a energia elétrica deve pesar no IPCA nos próximos meses?

## Destaques

- Reservatórios do SIN em 61,8% em 22/12/2026: média de 37,3% no mesmo dia dos dez anos anteriores (percentil 100)
- Energia elétrica no IPCA: 2026-12 −0,8%; 2027-01 −1,7%; 2027-02 +0,0%

![Energia armazenada no SIN](grafico-1.png)

## Resultados

**Energia elétrica residencial no IPCA**

| Mês | Variação (%) | Faixa de 90%: de | até | Contribuição (p.p.) | Δ EAR no mês anterior (p.p.) |
|---|---|---|---|---|---|
| 2026-12 | -0,83 | -7,18 | 5,52 | -0,03 | 0,71 |
| 2027-01 | -1,65 | -8,00 | 4,70 | -0,07 | 2,77 |
| 2027-02 | 0,04 | -6,31 | 6,39 | 0,00 | 8,61 |

*Peso no IPCA de 4,18%. Coeficiente da EAR: −0,145 p.p. por p.p.; EAR adiante pela variação média do mês.*

**Reservatórios do SIN**

| Data | EAR (%) | Média dos 10 anos (%) | Mínimo (%) | Máximo (%) | Percentil |
|---|---|---|---|---|---|
| 2026-12-22 | 61,8 | 37,3 | 21,2 | 61,4 | 100,0 |

*Mesmo dia do ano nos dez anos anteriores.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se a regressão com a variação dos reservatórios erra menos que a média do mesmo mês na energia elétrica do IPCA, fora da amostra

**Avaliação fora da amostra**

| Previsão | RMSE modelo | RMSE média do mês | p (DM) | Meses |
|---|---|---|---|---|
| Energia elétrica, 1 mês | 3,91 | 3,94 | 0,60 | 131,00 |

*Com a EAR observada; política tarifária (ICMS, Itaipu, contas de compensação) explica boa parte do erro.*

## Método

Reservatórios: energia armazenada (EAR) do Sistema Interligado Nacional, soma dos subsistemas do
ONS (% da capacidade), comparada ao mesmo dia dos dez anos anteriores.

Energia elétrica residencial no IPCA (SIDRA 1419 e 7060): regressão mensal em dummies de mês (os
reajustes das distribuidoras se concentram em certos meses) e na variação da EAR no mês anterior,
que move as bandeiras tarifárias. Projeção de 3 meses com a EAR seguindo a variação média de cada
mês. Avaliação fora da amostra desde 2016 contra a média do mesmo mês. A política tarifária (ICMS,
bônus de Itaipu, contas de compensação) pesa mais que a hidrologia, e o ganho é pequeno (ADR 0057).

## Fontes

- **EAR**: ONS, EAR diária por subsistema
- **IPCA 1419 v63**: IBGE SIDRA 1419
- **IPCA 7060 v63**: IBGE SIDRA 7060
- **IPCA 1419 v66**: IBGE SIDRA 1419
- **IPCA 7060 v66**: IBGE SIDRA 7060

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| ear | 2026-12-22 | 9122 |
| energia | 2026-11-01 | 179 |

*FPAS · satélite eletricidade · só dados públicos.*

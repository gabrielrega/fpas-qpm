# IPCA bottom-up

<span class='sub'>Edição 2026-11 · independente · IPCA até 2026-11; Focus de 2026-12-11 · gerada em 2026-12-15 16:21 UTC</span>

> Quanto vai ser o IPCA mês a mês até dezembro do ano seguinte, por grupo?

## Destaques

- IPCA de 5,0% em 2026 (Focus: 5,2%)
- IPCA de 5,0% em 2027 (Focus: 5,3%)
- Próximo mês (2026-12): 0,49%; Focus 0,70%

![IPCA mensal](grafico-1.png)

![IPCA 12 meses](grafico-2.png)

## Resultados

**Projeção anual**

| Ano | IPCA | Faixa de 80% | Focus | Livres | Administrados |
|---|---|---|---|---|---|
| 2026 | 5,0 | 4,7 a 5,3 | 5,2 | 5,4 | 3,8 |
| 2027 | 5,0 | 3,0 a 7,0 | 5,3 | 5,0 | 5,0 |

*% no ano, dezembro sobre dezembro.*

**Projeção mensal**

| Mês | IPCA | Livres | Alim. domicílio | Industriais | Serviços | Administrados | Focus |
|---|---|---|---|---|---|---|---|
| 2026-12 | 0,49 | 0,71 | 1,48 | 0,26 | 0,64 | -0,11 | 0,70 |
| 2027-01 | 0,43 | 0,50 | 1,18 | -0,04 | 0,53 | 0,23 | 0,67 |
| 2027-02 | 0,67 | 0,70 | 0,45 | 0,10 | 1,17 | 0,58 | 0,86 |
| 2027-03 | 0,46 | 0,44 | 0,92 | 0,15 | 0,40 | 0,54 | 0,55 |
| 2027-04 | 0,46 | 0,45 | 0,85 | 0,30 | 0,37 | 0,46 | 0,50 |
| 2027-05 | 0,41 | 0,34 | 0,49 | 0,32 | 0,29 | 0,60 | 0,37 |
| 2027-06 | 0,28 | 0,27 | 0,20 | 0,03 | 0,43 | 0,34 | 0,27 |
| 2027-07 | 0,26 | 0,22 | -0,03 | 0,01 | 0,46 | 0,39 | 0,27 |
| 2027-08 | 0,17 | 0,18 | -0,21 | 0,23 | 0,32 | 0,15 | 0,15 |
| 2027-09 | 0,33 | 0,28 | 0,05 | 0,22 | 0,42 | 0,48 | 0,31 |
| 2027-10 | 0,42 | 0,44 | 0,57 | 0,37 | 0,42 | 0,36 | 0,35 |
| 2027-11 | 0,42 | 0,41 | 0,70 | 0,16 | 0,44 | 0,43 | 0,30 |
| 2027-12 | 0,57 | 0,64 | 0,86 | 0,44 | 0,67 | 0,38 | 0,52 |

*Variação mensal, %, sem ajuste sazonal. Focus: mediana do último boletim.*

**Trimestres para o QPM**

| Trimestre | IPCA | Núcleo | Alim. + adm. | Meses |
|---|---|---|---|---|
| 2026T3 | 3,3 | 4,8 | 1,2 | 07/26 obs, 08/26 obs, 09/26 obs |
| 2026T4 | 3,4 | 1,4 | 6,3 | 10/26 obs, 11/26 obs, 12/26 proj |
| 2027T1 | 5,8 | 4,6 | 7,5 | 01/27 proj, 02/27 proj, 03/27 proj |

*Tri anualizado e dessazonalizado, %. Núcleo = industriais + serviços; alim. + adm. por diferença.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| DLA_CPI | 2026Q3 | 3,27 | – | 07/26 obs, 08/26 obs, 09/26 obs |
| DLA_CPIX | 2026Q3 | 4,76 | – | 07/26 obs, 08/26 obs, 09/26 obs |
| DLA_CPI | 2026Q4 | 3,39 | 1,55 a 5,23 | 10/26 obs, 11/26 obs, 12/26 proj |
| DLA_CPIX | 2026Q4 | 1,37 | – | 10/26 obs, 11/26 obs, 12/26 proj |
| DLA_CPI | 2027Q1 | 5,81 | 2,35 a 9,26 | 01/27 proj, 02/27 proj, 03/27 proj |
| DLA_CPIX | 2027Q1 | 4,62 | – | 01/27 proj, 02/27 proj, 03/27 proj |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: o bottom-up bate o sazonal ingênuo em h = 1 e h = 3 (RMSE mensal, ex-COVID)

**Avaliação fora da amostra**

| Horizonte | Bottom-up | Direto | Sazonal ingênuo | Focus |
|---|---|---|---|---|
| 1 mês | 0,28 | 0,30 | 0,36 | 0,17 |
| 3 meses | 0,30 | 0,32 | 0,36 | 0,31 |
| 6 meses | 0,33 | 0,33 | 0,36 | 0,33 |
| 12 meses | 0,34 | 0,34 | 0,37 | 0,34 |

*Pseudo-OOS desde dez/2012, sem 2020–21. O Focus tem cerca de 15 dias a mais de informação.*

## Método

Projeção mensal bottom-up de quatro grupos do IPCA: alimentação no domicílio, bens industriais,
serviços (livres) e administrados (agregado). Cada grupo é um modelo de regressão para o desvio
em relação à âncora (expectativa Focus 12 meses em taxa mensal), com sazonais, dois
autorregressivos e defasagens de commodities em dólar (IC-Br) e do câmbio; serviços têm também a
inércia do IPCA 12 meses. Estimação robusta a outliers, sem 2020. Os pesos dos grupos saem da
identidade de agregação e evoluem com os preços relativos. Eventos conhecidos (como o bônus de
Itaipu) entram no administrados. Avaliação pseudo-fora da amostra desde dez/2012 contra o
sazonal ingênuo, um modelo direto e o Focus.

No modo condicionado, a trajetória de câmbio dos meses projetados vem da projeção da casa
vigente (média trimestral do R$/US$ interpolada mês a mês); no independente, o câmbio fica
constante.

## Fontes

- **SGS 433**: BCB SGS 433
- **SGS 11428**: BCB SGS 11428
- **SGS 4449**: BCB SGS 4449
- **SGS 27864**: BCB SGS 27864
- **SGS 27863**: BCB SGS 27863
- **SGS 10844**: BCB SGS 10844
- **SGS 3698**: BCB SGS 3698
- **SGS 27574**: BCB SGS 27574
- **SGS 27575**: BCB SGS 27575
- **SGS 27576**: BCB SGS 27576
- **SGS 27577**: BCB SGS 27577
- **Focus**: BCB Olinda, boletim de 2026-12-11
- **dessazonalização**: fatores implícitos do IBGE (SIDRA 118)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| ipca | 2026-11-01 | 275 |
| alim | 2026-11-01 | 275 |
| ind | 2026-11-01 | 275 |
| serv | 2026-11-01 | 275 |
| adm | 2026-11-01 | 275 |
| ptax | 2026-11-01 | 275 |
| icbr | 2026-11-01 | 275 |
| exp12 | 2026-11-01 | 275 |

*FPAS · satélite ipca · só dados públicos.*

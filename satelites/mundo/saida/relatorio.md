# Economia global além dos EUA

<span class='sub'>Edição 2026-12-23 · independente · dados até 2026-12-23 · gerada em 2026-12-23 21:31 UTC</span>

> Como estão e para onde vão China e área do euro?

## Destaques

- FMI: China +4,5% em 2026 e +4,0% em 2027; área do euro +1,1% e +1,2%; mundo +3,4% em 2027
- Área do euro: PIB +1,3% em 4 trimestres (2026Q3), HICP +3,6% em 12 meses (2026-11), depósito do BCE em 2,75%
- China: PIB +4,5% em 4 trimestres (2026Q3), exportações +28,6% em 12 meses (2026-11)

![PIB real: FMI](grafico-1.png)

*De 2026 em diante, projeção do WEO.*

## Resultados

**PIB real: FMI**

| Economia | 2025 | 2026 | 2027 | 2028 |
|---|---|---|---|---|
| China | 5,0 | 4,5 | 4,0 | 4,0 |
| Área do euro | 1,2 | 1,1 | 1,2 | 1,3 |
| Mundo | 3,5 | 3,1 | 3,4 | 3,3 |
| EUA | 2,3 | 2,3 | 2,3 | 2,1 |

*PIB real (%); 2025 realizado ou estimado pelo FMI.*

**Inflação média: FMI**

| Economia | 2025 | 2026 | 2027 | 2028 |
|---|---|---|---|---|
| China | 0,0 | 1,0 | 1,4 | 1,6 |
| Área do euro | 2,1 | 3,1 | 2,8 | 2,2 |
| Mundo | 4,1 | 4,7 | 4,1 | 3,5 |
| EUA | 2,7 | 3,6 | 2,8 | 2,1 |

*Inflação média (%); 2025 realizado ou estimado pelo FMI.*

**China: dados recentes**

| Indicador | Período | Valor (%) | Anterior (%) |
|---|---|---|---|
| PIB real, em 4 trimestres | 2026Q3 | 4,5 | 4,3 |
| Exportações em dólares, 12 meses | 2026-11 | 28,6 | 36,8 |
| Importações em dólares, 12 meses | 2026-11 | 39,7 | 46,0 |
| Preços ao consumidor, 12 meses | 2026-11 | 0,6 | 0,7 |

*OCDE. Variação sobre o mesmo período do ano anterior.*

**Área do euro: dados recentes**

| Indicador | Período | Valor (%) |
|---|---|---|
| PIB real, trimestral anualizado | 2026Q3 | 1,55 |
| PIB real, em 4 trimestres | 2026Q3 | 1,27 |
| HICP, 12 meses | 2026-11 | 3,63 |
| Taxa de depósito do BCE | 2026-12-23 | 2,75 |

*FRED.*

## Avaliação

<span class='selo premissa'>premissa, sem avaliação fora da amostra</span> Critério: premissa oficial (FMI); sem avaliação fora da amostra

**Avaliação fora da amostra**

| Fonte |
|---|

*Premissas oficiais do FMI; dados recentes do FRED.*

## Método

Crescimento do PIB real e inflação média do World Economic Outlook do FMI (API do DataMapper) para
China, área do euro, mundo e EUA, no ano corrente e nos dois seguintes. Dados recentes da área do
euro pelo FRED: PIB real (variação trimestral anualizada e em 4 trimestres), HICP em 12 meses e
taxa de depósito do BCE. Dados recentes da China pela OCDE: PIB, exportações, importações e
preços. Sem modelo próprio: são premissas (ADR 0053), e o nowcast do PIB da China não bateu repetir o
último valor (ADR 0074). A API do FMI recusa acessos de servidores
de nuvem; sem ela, valem a última cópia local e as premissas digitadas em premissas.toml a cada WEO.

## Fontes

- **FMI NGDP_RPCH**: FMI, cópia local (download falhou: falha ao baixar https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/CHN/EURO/WEOWORLD/USA: <urlopen error Tunnel connection failed: 403 Forbidden (agent proxy: no rule or network setting allows this host)>)
- **FMI PCPIPCH**: FMI, cópia local (download falhou: falha ao baixar https://www.imf.org/external/datamapper/api/v1/PCPIPCH/CHN/EURO/WEOWORLD/USA: <urlopen error Tunnel connection failed: 403 Forbidden (agent proxy: no rule or network setting allows this host)>)
- **FRED CLVMNACSCAB1GQEA19**: FRED CLVMNACSCAB1GQEA19, cópia local até 01/07/2026 (download falhou: falha ao baixar https://fred.stlouisfed.org/graph/fredgraph.csv?id=CLVMNACSCAB1GQEA19: Remote end closed connection without response)
- **FRED CP0000EZ19M086NEST**: FRED CP0000EZ19M086NEST, cópia local até 01/11/2026 (download falhou: falha ao baixar https://fred.stlouisfed.org/graph/fredgraph.csv?id=CP0000EZ19M086NEST: Remote end closed connection without response)
- **FRED ECBDFR**: FRED ECBDFR, cópia local até 23/12/2026 (download falhou: falha ao baixar https://fred.stlouisfed.org/graph/fredgraph.csv?id=ECBDFR: Remote end closed connection without response)
- **China, PIB real, em 4 trimestres**: OCDE, Key Economic Indicators
- **China, Exportações em dólares, 12 meses**: OCDE, Key Economic Indicators
- **China, Importações em dólares, 12 meses**: OCDE, Key Economic Indicators
- **China, Preços ao consumidor, 12 meses**: OCDE, Key Economic Indicators

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| pib_ea | 2026-07-01 | 127 |
| hicp_ea | 2026-11-01 | 360 |
| deposito_bce | 2026-12-23 | 10219 |

*FPAS · satélite mundo · só dados públicos.*

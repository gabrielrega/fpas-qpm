# Economia global além dos EUA

<span class='sub'>Edição 2026-12-17 · independente · dados até 2026-12-17 · gerada em 2026-12-17 13:24 UTC</span>

> Como estão e para onde vão China e área do euro?

## Destaques

- FMI: China +4,5% em 2026 e +4,0% em 2027; área do euro +1,1% e +1,2%; mundo +3,4% em 2027
- Área do euro: PIB +1,3% em 4 trimestres (2026Q3), HICP +4,0% em 12 meses (2026-10), depósito do BCE em 2,50%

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

**Área do euro: dados recentes**

| Indicador | Período | Valor (%) |
|---|---|---|
| PIB real, trimestral anualizado | 2026Q3 | 1,55 |
| PIB real, em 4 trimestres | 2026Q3 | 1,27 |
| HICP, 12 meses | 2026-10 | 4,01 |
| Taxa de depósito do BCE | 2026-12-17 | 2,50 |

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
taxa de depósito do BCE. Sem modelo próprio: são premissas, e o nowcast da China fica para quando
houver série pública mensal com histórico (ADR 0053). A API do FMI recusa acessos de servidores
de nuvem; sem ela, valem a última cópia local e as premissas digitadas em premissas.toml a cada WEO.

## Fontes

- **FMI NGDP_RPCH**: FMI, World Economic Outlook (DataMapper)
- **FMI PCPIPCH**: FMI, World Economic Outlook (DataMapper)
- **FRED CLVMNACSCAB1GQEA19**: FRED CLVMNACSCAB1GQEA19 (API)
- **FRED CP0000EZ19M086NEST**: FRED CP0000EZ19M086NEST (API)
- **FRED ECBDFR**: FRED ECBDFR (API)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| pib_ea | 2026-07-01 | 127 |
| hicp_ea | 2026-10-01 | 359 |
| deposito_bce | 2026-12-17 | 10213 |

*FPAS · satélite mundo · só dados públicos.*

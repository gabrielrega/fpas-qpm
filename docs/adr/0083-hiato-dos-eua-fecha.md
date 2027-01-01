# ADR 0083 — Hiato dos EUA fecha no horizonte do FOMC

- **Status:** Aceita (implementada na 1.39.0)
- **Data da decisão:** 2027-01-01
- **Origem:** investigação do PIB de 2028 da casa; regra aprovada pelo Gabriel
- **Substitui em parte:** [ADR 0016](0016-premissas-externas-so-eua.md), na trajetória do hiato

## Contexto

O satélite partia do último hiato (PIB sobre o potencial do CBO) e acumulava a diferença entre o crescimento da mediana do FOMC e o do potencial do CBO. As duas fontes têm potenciais diferentes, e nada fazia o hiato fechar: ele ia de 2,0% no 4º trimestre de 2026 a 2,8% no início de 2030. Isso destoa do próprio FOMC, que projeta PCE de 2,0% em 2029 e juros em queda.

Com o coeficiente de 0,216 na curva IS, o hiato americano explicava 0,8 p.p. do PIB da casa em 2028 (3,2%, contra 2,1% no modelo sem tunes).

## Decisão

- O primeiro trimestre projetado continua usando o crescimento do FOMC e o potencial do CBO.
- Daí em diante, o hiato fecha em linha reta e chega a zero no 1º trimestre seguinte ao último ano das medianas do FOMC (hoje, 2030T1). Vale também para hiato negativo.

## Evidência

Casa da rodada 2027-01-3, vintage 2027-01-01-2:

| Hiato dos EUA | PIB 2027 | PIB 2028 | PIB 2029 | IPCA 2028 | Selic fim de 2028 |
|---|---|---|---|---|---|
| Acumulado (até a 1.38.0) | 1,43 | 3,18 | 2,54 | 3,10 | 11,49 |
| Parado em 2,0% | 1,36 | 3,00 | 2,40 | 3,07 | 11,34 |
| Cai à metade até 2030T1 | 1,30 | 2,80 | 2,17 | 3,04 | 11,18 |
| **Fecha até 2030T1** | 1,24 | 2,60 | 1,96 | 3,00 | 11,01 |
| Sem tune (AR(1) do modelo) | 1,04 | 2,36 | 2,11 | 2,93 | 10,74 |

## Alternativas consideradas

- **Trocar o potencial do CBO pelo crescimento de longo prazo do FOMC (2,2%):** quase não muda (PIB de 3,13% em 2028), porque o hiato de partida não fecha.
- **AR(1) do modelo:** fecha em cerca de dois anos, mais rápido do que a queda da inflação que o FOMC projeta.

## Consequências

- É premissa de coerência, não avaliada fora da amostra. O crescimento dos EUA implícito fica abaixo da mediana do FOMC.
- O coeficiente de 0,216 segue em aberto: com dados até 2018, ele cai para perto de 0,07.

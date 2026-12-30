# Petróleo

<span class='sub'>Edição 2026-12-29 · independente · Brent até 29/12/2026 · gerada em 2026-12-30 19:52 UTC</span>

> Qual trajetória de Brent usar?

## Destaques

- Brent de 88,09 US$/barril em 29/12/2026; média de 104,1 no 2026Q4
- STEO de 03/12/2026: 77,0 US$/barril no 2027Q4 (faixa de 90% de 44,9 a 132,2)

![Brent: histórico e premissa](grafico-1.png)

*Faixa de 90%.*

## Resultados

**Brent: premissa e cenários**

| Trimestre | Baixo | Base (STEO) | Alto | Composição |
|---|---|---|---|---|
| 2026Q4 | 89,1 | 104,1 | 121,7 | 62 dias observados, 1 meses do STEO |
| 2027Q1 | 70,2 | 92,0 | 120,5 | 0 dias observados, 3 meses do STEO |
| 2027Q2 | 60,5 | 88,7 | 129,9 | 0 dias observados, 3 meses do STEO |
| 2027Q3 | 52,0 | 83,0 | 132,5 | 0 dias observados, 3 meses do STEO |
| 2027Q4 | 44,9 | 77,0 | 132,2 | 0 dias observados, 3 meses do STEO |

*US$/barril, média do trimestre. STEO de 03/12/2026. Faixa de 90% com σ = 16,4% por trimestre.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| L_POIL | 2026Q4 | 104,12 | 89,08 a 121,69 | 62 dias observados e 1 meses do STEO |
| L_POIL | 2027Q1 | 92,00 | 70,22 a 120,54 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q2 | 88,67 | 60,51 a 129,94 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q3 | 83,00 | 51,98 a 132,54 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q4 | 77,00 | 44,85 a 132,19 | 0 dias observados e 3 meses do STEO |

## Avaliação

<span class='selo premissa'>premissa, sem avaliação fora da amostra</span> Critério: premissa oficial (EIA); sem avaliação fora da amostra

**Avaliação fora da amostra**

| Fonte |
|---|

*Premissa da EIA; cenários pela volatilidade histórica.*

## Método

Premissa: o Short-Term Energy Outlook (STEO) da EIA para o Brent spot (série BREPUUS), mês a mês
até o fim do ano seguinte, em médias trimestrais. No trimestre corrente, a média diária já
observada (EIA, Brent spot) e o STEO nos meses que faltam. Cenários alto e baixo: a premissa vezes
exp(±1,645·σ·√h), com σ o desvio da variação trimestral do log do Brent desde 2004 e h os
trimestres à frente (faixa de 90%).

Para o QPM, sugere o Brent (L_POIL, US$/barril) de cada trimestre da trajetória; o bloco de
petróleo do modelo leva a variação real do Brent em reais ao não-núcleo da inflação (ADR 0056).

## Fontes

- **STEO**: EIA, Short-Term Energy Outlook
- **Brent diário**: EIA, Brent spot (RBRTE)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| brent_diario | 2026-12-29 | 9160 |

*FPAS · satélite petroleo · só dados públicos.*

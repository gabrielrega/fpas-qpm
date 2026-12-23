# Petróleo

<span class='sub'>Edição 2026-12-22 · independente · Brent até 22/12/2026 · gerada em 2026-12-23 21:38 UTC</span>

> Qual trajetória de Brent usar?

## Destaques

- Brent de 93,05 US$/barril em 22/12/2026; média de 104,4 no 2026Q4
- STEO de 03/12/2026: 77,0 US$/barril no 2027Q4 (faixa de 90% de 44,8 a 132,2)

![Brent: histórico e premissa](grafico-1.png)

*Faixa de 90%.*

## Resultados

**Brent: premissa e cenários**

| Trimestre | Baixo | Base (STEO) | Alto | Composição |
|---|---|---|---|---|
| 2026Q4 | 89,3 | 104,4 | 122,0 | 59 dias observados, 1 meses do STEO |
| 2027Q1 | 70,2 | 92,0 | 120,6 | 0 dias observados, 3 meses do STEO |
| 2027Q2 | 60,5 | 88,7 | 129,9 | 0 dias observados, 3 meses do STEO |
| 2027Q3 | 52,0 | 83,0 | 132,6 | 0 dias observados, 3 meses do STEO |
| 2027Q4 | 44,8 | 77,0 | 132,2 | 0 dias observados, 3 meses do STEO |

*US$/barril, média do trimestre. STEO de 03/12/2026. Faixa de 90% com σ = 16,4% por trimestre.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| L_POIL | 2026Q4 | 104,36 | 89,28 a 121,98 | 59 dias observados e 1 meses do STEO |
| L_POIL | 2027Q1 | 92,00 | 70,21 a 120,55 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q2 | 88,67 | 60,50 a 129,95 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q3 | 83,00 | 51,97 a 132,55 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q4 | 77,00 | 44,85 a 132,21 | 0 dias observados e 3 meses do STEO |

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
| brent_diario | 2026-12-22 | 9157 |

*FPAS · satélite petroleo · só dados públicos.*

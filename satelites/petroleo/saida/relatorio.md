# Petróleo

<span class='sub'>Edição 2026-12-15 · independente · Brent até 15/12/2026 · gerada em 2026-12-17 13:44 UTC</span>

> Qual trajetória de Brent usar?

## Destaques

- Brent de 83,33 US$/barril em 15/12/2026; média de 104,7 no 2026Q4
- STEO de 03/12/2026: 77,0 US$/barril no 2027Q4 (faixa de 90% de 44,8 a 132,2)

![Brent: histórico e premissa](grafico-1.png)

*Faixa de 90%.*

## Resultados

**Brent: premissa e cenários**

| Trimestre | Baixo | Base (STEO) | Alto | Composição |
|---|---|---|---|---|
| 2026Q4 | 89,5 | 104,7 | 122,4 | 54 dias observados, 1 meses do STEO |
| 2027Q1 | 70,2 | 92,0 | 120,6 | 0 dias observados, 3 meses do STEO |
| 2027Q2 | 60,5 | 88,7 | 130,0 | 0 dias observados, 3 meses do STEO |
| 2027Q3 | 52,0 | 83,0 | 132,6 | 0 dias observados, 3 meses do STEO |
| 2027Q4 | 44,8 | 77,0 | 132,2 | 0 dias observados, 3 meses do STEO |

*US$/barril, média do trimestre. STEO de 03/12/2026. Faixa de 90% com σ = 16,4% por trimestre.*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| L_POIL | 2026Q4 | 104,67 | 89,54 a 122,35 | 54 dias observados e 1 meses do STEO |
| L_POIL | 2027Q1 | 92,00 | 70,20 a 120,56 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q2 | 88,67 | 60,49 a 129,97 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q3 | 83,00 | 51,96 a 132,58 | 0 dias observados e 3 meses do STEO |
| L_POIL | 2027Q4 | 77,00 | 44,84 a 132,24 | 0 dias observados e 3 meses do STEO |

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

- **STEO**: EIA STEO, cópia local (download falhou: `Import openpyxl` failed.  Use pip, conda, or your preferred package management tool to install the openpyxl package.)
- **Brent diário**: EIA, Brent spot (RBRTE), cópia local até 15/12/2026 (download falhou: `Import python-calamine` failed.  Use pip, conda, or your preferred package management tool to install the python-calamine package.)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| brent_diario | 2026-12-15 | 9152 |

*FPAS · satélite petroleo · só dados públicos.*

# Mercado de trabalho

<span class='sub'>Edição 2026-11 · independente · PNAD até 11/2026; Caged até 11/2026 · gerada em 2026-12-31 20:44 UTC</span>

> Para onde vão desemprego, ocupação e massa salarial nos próximos 12 meses?

## Destaques

- Desocupação dessazonalizada de 5,4% em 11/2026 (sem ajuste: 5,0%)
- Em 11/2027: 5,9%, com 103,6 milhões de ocupados
- Massa de rendimento real: 2,7% em 12 meses em 11/2027
- Emprego formal (Caged) até 11/2026: 0,03% ao mês na média de 3 meses

![Taxa de desocupação, dessazonalizada](grafico-1.png)

## Resultados

**Projeção mensal (dessazonalizada)**

| Mês | Desocupação (%) | Ocupados (milhões) | Rendimento real (R$) | Massa real, 12 meses (%) |
|---|---|---|---|---|
| 12/2026 | 5,46 | 103,17 | 3.732,55 | 2,68 |
| 01/2027 | 5,50 | 103,20 | 3.739,49 | 2,11 |
| 02/2027 | 5,53 | 103,24 | 3.746,17 | 2,07 |
| 03/2027 | 5,57 | 103,28 | 3.752,79 | 1,68 |
| 04/2027 | 5,61 | 103,33 | 3.759,38 | 2,08 |
| 05/2027 | 5,65 | 103,37 | 3.765,98 | 2,92 |
| 06/2027 | 5,68 | 103,42 | 3.772,59 | 3,14 |
| 07/2027 | 5,72 | 103,46 | 3.779,21 | 2,78 |
| 08/2027 | 5,76 | 103,51 | 3.785,84 | 2,69 |
| 09/2027 | 5,80 | 103,56 | 3.792,48 | 2,74 |
| 10/2027 | 5,84 | 103,60 | 3.799,14 | 2,75 |
| 11/2027 | 5,88 | 103,65 | 3.805,80 | 2,65 |

*Trimestre móvel terminado no mês. Dessazonalização própria (fatores mensais nas variações, sem 2020–21).*

**Desocupação por trimestre**

| Trimestre | Média (%) |
|---|---|
| 2026T3 | 5,35 |
| 2026T4 | 5,43 |
| 2027T1 | 5,53 |
| 2027T2 | 5,65 |
| 2027T3 | 5,76 |

*Média dos meses dessazonalizados; o trimestre civil é o trimestre móvel do último mês.*

**Anual**

| Ano | Desocupação média (%) | Ocupação (%) | Massa real (%) |
|---|---|---|---|
| 2026 | 5,41 | 1,07 | 5,02 |

*Variações da média anual.*

**Equação da desocupação**

| Termo | Coeficiente |
|---|---|
| constante | 0,027 |
| Δu(t−1) | 0,390 |
| Δu(t−2) | 0,090 |
| emprego formal | -0,270 |

*Desvio do resíduo: 0,100 p.p. por mês.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: o modelo com o Caged erra menos que o passeio aleatório e que o modelo sem o Caged em 3 e 6 meses (RMSE da desocupação dessazonalizada, pseudo-fora da amostra desde 2016)

**Avaliação fora da amostra**

| Horizonte | Com Caged | Sem Caged | Passeio aleatório | Origens |
|---|---|---|---|---|
| 1 mês | 0,10 | 0,11 | 0,17 | 108,00 |
| 3 meses | 0,28 | 0,31 | 0,48 | 106,00 |
| 6 meses | 0,51 | 0,62 | 0,92 | 103,00 |
| 12 meses | 1,20 | 1,55 | 1,78 | 97,00 |

*Pseudo-fora da amostra desde 2016, sem alvos em 2020–21; o Caged depois da origem não é usado.*

## Método

Séries mensais da PNAD Contínua (trimestre móvel): taxa de desocupação, população ocupada,
rendimento real habitual e massa de rendimento real, dessazonalizadas por fatores mensais aditivos
nas variações (sem 2020–21); e o estoque de emprego formal dessazonalizado do Novo Caged. A
variação da desocupação depende das duas variações anteriores e do crescimento médio de 3 meses do
emprego formal; a da ocupação, da anterior e do emprego formal; o rendimento real segue um AR(1) da
variação, e a massa é ocupação vezes rendimento. O emprego formal usa os meses já divulgados do
Caged e, depois, um AR(1). Avaliação pseudo-fora da amostra desde 2016 contra o passeio aleatório
e o mesmo modelo sem o Caged.

Não sugere tunes ao QPM (o desemprego não é variável tunável): é insumo do bloco a jusante de
trabalho e referência para o hiato.

## Fontes

- **desocupacao**: BCB SGS 24369
- **ocupados**: BCB SGS 24379
- **rendimento**: BCB SGS 24382
- **massa**: BCB SGS 28545
- **caged**: BCB SGS 28784

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| desocupacao | 2026-11-01 | 177 |
| ocupados | 2026-11-01 | 177 |
| rendimento | 2026-11-01 | 177 |
| massa | 2026-11-01 | 177 |
| caged | 2026-11-01 | 179 |

*FPAS · satélite trabalho · só dados públicos.*

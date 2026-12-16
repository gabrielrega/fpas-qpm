# Mercado de trabalho

<span class='sub'>Edição 2026-10 · independente · PNAD até 10/2026; Caged até 09/2026 · gerada em 2026-12-16 18:27 UTC</span>

> Para onde vão desemprego, ocupação e massa salarial nos próximos 12 meses?

## Destaques

- Desocupação dessazonalizada de 5,4% em 10/2026 (sem ajuste: 5,1%)
- Em 10/2027: 5,6%, com 103,8 milhões de ocupados
- Massa de rendimento real: 2,8% em 12 meses em 10/2027
- Emprego formal (Caged) até 09/2026: 0,07% ao mês na média de 3 meses

![Taxa de desocupação, dessazonalizada](grafico-1.png)

## Resultados

**Projeção mensal (dessazonalizada)**

| Mês | Desocupação (%) | Ocupados (milhões) | Rendimento real (R$) | Massa real, 12 meses (%) |
|---|---|---|---|---|
| 11/2026 | 5,42 | 103,17 | 3.706,28 | 3,42 |
| 12/2026 | 5,44 | 103,19 | 3.713,27 | 2,54 |
| 01/2027 | 5,46 | 103,23 | 3.719,92 | 1,97 |
| 02/2027 | 5,48 | 103,28 | 3.726,47 | 1,95 |
| 03/2027 | 5,50 | 103,34 | 3.733,00 | 1,58 |
| 04/2027 | 5,52 | 103,41 | 3.739,52 | 1,99 |
| 05/2027 | 5,53 | 103,47 | 3.746,06 | 2,86 |
| 06/2027 | 5,55 | 103,54 | 3.752,60 | 3,09 |
| 07/2027 | 5,57 | 103,60 | 3.759,16 | 2,76 |
| 08/2027 | 5,59 | 103,67 | 3.765,72 | 2,68 |
| 09/2027 | 5,61 | 103,73 | 3.772,30 | 2,74 |
| 10/2027 | 5,64 | 103,79 | 3.778,89 | 2,77 |

*Trimestre móvel terminado no mês. Dessazonalização própria (fatores mensais nas variações, sem 2020–21).*

**Desocupação por trimestre**

| Trimestre | Média (%) |
|---|---|
| 2026T3 | 5,35 |
| 2026T4 | 5,42 |
| 2027T1 | 5,48 |
| 2027T2 | 5,53 |
| 2027T3 | 5,59 |

*Média dos meses dessazonalizados; o trimestre civil é o trimestre móvel do último mês.*

**Anual**

| Ano | Desocupação média (%) | Ocupação (%) | Massa real (%) |
|---|---|---|---|
| 2026 | 5,41 | 1,07 | 5,00 |

*Variações da média anual.*

**Equação da desocupação**

| Termo | Coeficiente |
|---|---|
| constante | 0,027 |
| Δu(t−1) | 0,391 |
| Δu(t−2) | 0,091 |
| emprego formal | -0,268 |

*Desvio do resíduo: 0,100 p.p. por mês.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: o modelo com o Caged erra menos que o passeio aleatório e que o modelo sem o Caged em 3 e 6 meses (RMSE da desocupação dessazonalizada, pseudo-fora da amostra desde 2016)

**Avaliação fora da amostra**

| Horizonte | Com Caged | Sem Caged | Passeio aleatório | Origens |
|---|---|---|---|---|
| 1 mês | 0,10 | 0,11 | 0,17 | 107,00 |
| 3 meses | 0,28 | 0,31 | 0,48 | 105,00 |
| 6 meses | 0,51 | 0,62 | 0,93 | 102,00 |
| 12 meses | 1,20 | 1,55 | 1,79 | 96,00 |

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
| desocupacao | 2026-10-01 | 176 |
| ocupados | 2026-10-01 | 176 |
| rendimento | 2026-10-01 | 176 |
| massa | 2026-10-01 | 176 |
| caged | 2026-09-01 | 177 |

*FPAS · satélite trabalho · só dados públicos.*

# Combustíveis no Brasil

<span class='sub'>Edição 2026-11 · independente · IPCA até 2026-11 · gerada em 2026-12-29 20:44 UTC</span>

> Quanto do Brent e do câmbio chega à gasolina, ao diesel e ao gás de botijão no IPCA?

## Destaques

- Gasolina: +0,9% em 2027
- Óleo diesel: −7,9% em 2027
- Gás de botijão: +0,4% em 2027
- Contribuição dos meses projetados ao IPCA: −0,06 p.p. em 2026 e +0,03 p.p. em 2027
- Gasolina: produtor recebe 10% menos que a paridade de importação, descontados os tributos e somada a subvenção (semana de 14/12)
- Óleo diesel: produtor recebe 10% mais que a paridade de importação, descontados os tributos e somada a subvenção (semana de 14/12)

![Combustíveis no IPCA em 12 meses](grafico-1.png)

![Defasagem contra a paridade de importação](grafico-2.png)

*Negativo: o produtor recebe menos que a paridade. De abril a agosto de 2026, o preço do diesel na ANP alterna semanas que parecem com e sem o desconto da subvenção: a defasagem do diesel nesse período não é confiável.*

## Resultados

**Combustíveis no IPCA: ano**

| Item | Peso no IPCA (%) | Repasse em 4 meses | 2026 (%) | 2027 (%) |
|---|---|---|---|---|
| Gasolina | 5,11 | 0,15 | 3,32 | 0,87 |
| Óleo diesel | 0,26 | 0,45 | 16,50 | -7,91 |
| Gás de botijão | 1,25 | 0,07 | 4,12 | 0,38 |

*Dezembro sobre dezembro, com o realizado até 2026-11 e a projeção depois. Repasse: p.p. do item por 1% de Brent em reais, somado no mês e nos três anteriores, desde mai/2023. Brent pelo STEO de 03/12/2026; câmbio parado.*

**Mês em curso pelo preço de produtor da ANP**

| Item | Mês | Variação no IPCA (%) | Semanas da ANP | RMSE com a ANP | RMSE com o Brent | p (DM) | Meses avaliados |
|---|---|---|---|---|---|---|---|
| Gasolina | 2026-12 | -0,91 | 2 | 2,34 | 3,04 | 0,10 | 110 |
| Óleo diesel | 2026-12 | -0,79 | 2 | 2,23 | 3,06 | 0,00 | 110 |

*Substitui a projeção pelo Brent no primeiro mês. RMSE em p.p. ao mês, fora da amostra, com o mês completo.*

**Defasagem contra a paridade de importação**

| Produto | Semana de | Preço de produtor (R$/l) | Recebido (R$/l) | Paridade (R$/l) | Defasagem (R$/l) | Defasagem (%) | Média de 4 semanas (%) | Média de 52 semanas (%) |
|---|---|---|---|---|---|---|---|---|
| Gasolina | 14/12/2026 | 3,12 | 3,12 | 3,48 | -0,36 | -10,29 | -9,50 | -2,79 |
| Óleo diesel | 14/12/2026 | 3,72 | 5,84 | 5,30 | 0,54 | 10,22 | 5,20 | 3,86 |

*Recebido: preço de produtor sem PIS/Cofins e Cide e com a subvenção federal (premissas.toml, valores aproximados). Paridade: média de cinco portos, sem tributos (S&P Global, publicada pela ANP). Negativo: abaixo da paridade.*

**Projeção mensal**

| Mês | Brent em reais (%) | Gasolina (%) | Óleo diesel (%) | Gás de botijão (%) | Contribuição ao IPCA (p.p.) |
|---|---|---|---|---|---|
| 2026-12 | -0,61 | -0,91 | -0,79 | -0,63 | -0,06 |
| 2027-01 | -2,13 | 0,79 | -0,66 | 0,59 | 0,05 |
| 2027-02 | -1,08 | -0,51 | -1,39 | -0,39 | -0,03 |
| 2027-03 | -1,09 | 0,22 | -0,27 | 0,10 | 0,01 |
| 2027-04 | -1,10 | 0,13 | -0,32 | 0,04 | 0,01 |
| 2027-05 | -1,12 | 0,18 | -0,25 | 0,06 | 0,01 |
| 2027-06 | -2,27 | 0,07 | -0,52 | 0,08 | 0,00 |
| 2027-07 | -2,33 | 0,03 | -0,63 | -0,01 | -0,00 |
| 2027-08 | -2,38 | 0,05 | -0,72 | 0,01 | 0,00 |
| 2027-09 | -2,44 | -0,01 | -0,82 | -0,02 | -0,00 |
| 2027-10 | -2,50 | -0,02 | -0,85 | -0,03 | -0,00 |
| 2027-11 | -2,56 | -0,03 | -0,88 | -0,03 | -0,00 |
| 2027-12 | -2,63 | -0,04 | -0,91 | -0,03 | -0,00 |

*Variação no mês.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se, com o Brent conhecido, erra menos que a média histórica na variação mensal da gasolina e do diesel no IPCA, fora da amostra

**Avaliação fora da amostra**

| Item | RMSE modelo | RMSE média | p (DM) | Meses |
|---|---|---|---|---|
| Gasolina | 3,04 | 3,41 | 0,09 | 110,00 |
| Óleo diesel | 3,06 | 3,52 | 0,05 | 110,00 |
| Gás de botijão | 1,44 | 1,48 | 0,48 | 110,00 |

*Previsão de 1 mês com o Brent em reais conhecido (avaliação do repasse, não do Brent).*

## Método

Para gasolina, óleo diesel e gás de botijão (itens do IPCA, tabelas 1419 e 7060 do SIDRA),
regressão mensal da variação do item na variação do Brent em reais (Brent spot da EIA vezes a
PTAX) no mês e nos três anteriores, estimada no regime de preços atual da Petrobras (desde maio de
2023). Projeção com o Brent observado e, adiante, o STEO da EIA, com o câmbio parado na última
PTAX. Contribuição ao IPCA: peso do item vezes a variação.

Avaliação fora da amostra desde out/2017: previsão de 1 mês com o Brent conhecido, regressão com os
meses desde out/2016 (paridade de importação e regime atual), contra a média do mesmo período.

Mês em curso: a gasolina e o diesel saem do preço semanal de produtor da ANP, que chega antes do IPCA:
regressão na variação da média do mês e no carrego do fim do mês anterior, desde out/2016.

Defasagem: preço de produtor sem PIS/Cofins e Cide e com a subvenção federal (premissas.toml) contra
a paridade de importação que a ANP publica (S&P Global, média de cinco portos). É acompanhamento: não
melhorou a previsão do IPCA (ADR 0068).

## Fontes

- **IPCA 1419 v63**: IBGE SIDRA 1419 (tabela encerrada)
- **IPCA 7060 v63**: IBGE SIDRA 7060
- **IPCA 1419 v66**: IBGE SIDRA 1419 (tabela encerrada)
- **IPCA 7060 v66**: IBGE SIDRA 7060
- **Brent**: EIA, Brent spot (RBRTE)
- **PTAX**: BCB SGS 1, cópia local até 28/12/2026 (download falhou: SGS 1: resposta inválida em todas as tentativas)
- **STEO**: EIA, Short-Term Energy Outlook
- **Preço de produtor, gasolina**: ANP, preços médios ponderados de produtores e importadores
- **Paridade, gasolina**: ANP, preços de paridade de importação
- **Preço de produtor, diesel**: ANP, preços médios ponderados de produtores e importadores
- **Paridade, diesel**: ANP, preços de paridade de importação

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| gasolina | 2026-11-01 | 179 |
| diesel | 2026-11-01 | 179 |
| glp | 2026-11-01 | 179 |
| brent | 2026-12-22 | 9157 |

*FPAS · satélite combustiveis · só dados públicos.*

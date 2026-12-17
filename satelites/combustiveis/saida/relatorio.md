# Combustíveis no Brasil

<span class='sub'>Edição 2026-11 · independente · IPCA até 2026-11 · gerada em 2026-12-17 14:23 UTC</span>

> Quanto do Brent e do câmbio chega à gasolina, ao diesel e ao gás de botijão no IPCA?

## Destaques

- Gasolina: +1,0% em 2027
- Óleo diesel: −7,6% em 2027
- Gás de botijão: +0,5% em 2027
- Contribuição dos meses projetados ao IPCA: +0,04 p.p. em 2026 e +0,03 p.p. em 2027

![Combustíveis no IPCA em 12 meses](grafico-1.png)

## Resultados

**Combustíveis no IPCA: ano**

| Item | Peso no IPCA (%) | Repasse em 4 meses | 2026 (%) | 2027 (%) |
|---|---|---|---|---|
| Gasolina | 5,11 | 0,15 | 5,14 | 0,96 |
| Óleo diesel | 0,26 | 0,45 | 18,98 | -7,57 |
| Gás de botijão | 1,25 | 0,07 | 4,10 | 0,52 |

*Dezembro sobre dezembro, com o realizado até 2026-11 e a projeção depois. Repasse: p.p. do item por 1% de Brent em reais, somado no mês e nos três anteriores, desde mai/2023. Brent pelo STEO de 03/12/2026; câmbio parado.*

**Projeção mensal**

| Mês | Brent em reais (%) | Gasolina (%) | Óleo diesel (%) | Gás de botijão (%) | Contribuição ao IPCA (p.p.) |
|---|---|---|---|---|---|
| 2026-12 | 1,14 | 0,83 | 1,32 | -0,65 | 0,04 |
| 2027-01 | -2,13 | 0,84 | -0,52 | 0,73 | 0,05 |
| 2027-02 | -1,08 | -0,54 | -1,29 | -0,42 | -0,04 |
| 2027-03 | -1,09 | 0,30 | -0,14 | 0,14 | 0,02 |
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

## Fontes

- **IPCA 1419 v63**: IBGE SIDRA 1419, cópia local até 201912 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/1419/n1/all/v/63/p/all/c315/7657,7659,7482: HTTP Error 403: Forbidden)
- **IPCA 7060 v63**: IBGE SIDRA 7060, cópia local até 202611 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/63/p/all/c315/7657,7659,7482: HTTP Error 403: Forbidden)
- **IPCA 1419 v66**: IBGE SIDRA 1419, cópia local até 201912 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/1419/n1/all/v/66/p/all/c315/7657,7659,7482: HTTP Error 403: Forbidden)
- **IPCA 7060 v66**: IBGE SIDRA 7060, cópia local até 202611 (download falhou: falha ao baixar https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/66/p/all/c315/7657,7659,7482: HTTP Error 403: Forbidden)
- **Brent**: EIA, Brent spot (RBRTE), cópia local até 15/12/2026 (download falhou: `Import python-calamine` failed.  Use pip, conda, or your preferred package management tool to install the python-calamine package.)
- **PTAX**: BCB SGS 1, cópia local até 16/12/2026 (download falhou: SGS 1: resposta inválida em todas as tentativas)
- **STEO**: EIA STEO, cópia local (download falhou: `Import openpyxl` failed.  Use pip, conda, or your preferred package management tool to install the openpyxl package.)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| gasolina | 2026-11-01 | 179 |
| diesel | 2026-11-01 | 179 |
| glp | 2026-11-01 | 179 |
| brent | 2026-12-15 | 9152 |

*FPAS · satélite combustiveis · só dados públicos.*

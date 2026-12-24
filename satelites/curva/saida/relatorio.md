# Curva de juros

<span class='sub'>Edição 2026-12-22 · independente · Tesouro Direto em 22/12/2026 · gerada em 2026-12-24 01:01 UTC</span>

> Quanto da curva de juros é expectativa de Selic e quanto é prêmio?

## Destaques

- Prefixado de 13,50% em 1 ano, 13,56% em 2 e 13,85% em 5 (22/12/2026)
- Prêmio de prazo de 1,05 p.p. em 2 anos e 2,65 p.p. em 5 anos, contra médias de 0,82 e 1,92 desde 2010
- Inflação implícita de 6,03% em 5 anos, contra 4,27% no Focus; juro real de 7,37% em 5 anos

![Taxas prefixadas](grafico-1.png)

*Nelson-Siegel, fim do mês.*

![Prêmio de prazo](grafico-2.png)

*Taxa prefixada menos a Selic média esperada no Focus.*

![Curva prefixada](grafico-3.png)

*Prazo em anos.*

## Resultados

**Curva prefixada e prêmio de prazo**

| Prazo | Taxa (% a.a.) | Selic média esperada (Focus) | Prêmio (p.p.) | Prêmio médio desde 2010 |
|---|---|---|---|---|
| 1 ano | 13,50 | 13,21 | 0,30 | 0,25 |
| 2 anos | 13,56 | 12,51 | 1,05 | 0,82 |
| 3 anos | 13,65 | 11,91 | 1,74 | 1,29 |
| 5 anos | 13,85 | 11,19 | 2,65 | 1,92 |

*Nelson-Siegel nos prefixados do Tesouro Direto (LTN e NTN-F) em 22/12/2026. Selic esperada: meta atual e medianas de fim de ano do Focus, interpoladas por mês. Prêmio = taxa − Selic esperada (aproximação aritmética).*

**Curva real (IPCA+)**

| Prazo | Taxa real (% a.a.) |
|---|---|
| 2 anos | 6,70 |
| 5 anos | 7,37 |
| 10 anos | 7,31 |

*Nelson-Siegel nas NTN-B e NTN-B Principal do Tesouro Direto.*

**Inflação implícita**

| Prazo | Prefixada | Real | Implícita | IPCA esperado (Focus) |
|---|---|---|---|---|
| 2 anos | 13,56 | 6,70 | 6,43 | 4,72 |
| 5 anos | 13,85 | 7,37 | 6,03 | 4,27 |

*Implícita = (1 + prefixada)/(1 + real) − 1, % a.a. A diferença para o Focus inclui o prêmio de risco de inflação.*

**Projeção da curva fora da amostra**

| Horizonte | Prazo | Nelson-Siegel dinâmico | Passeio aleatório | Origens |
|---|---|---|---|---|
| 3 meses | 1a | 1,402 | 1,148 | 153,000 |
| 3 meses | 2a | 1,353 | 1,142 | 153,000 |
| 3 meses | 3a | 1,330 | 1,163 | 153,000 |
| 3 meses | 5a | 1,270 | 1,152 | 153,000 |
| 6 meses | 1a | 2,303 | 1,945 | 150,000 |
| 6 meses | 2a | 2,101 | 1,780 | 150,000 |
| 6 meses | 3a | 1,989 | 1,729 | 150,000 |
| 6 meses | 5a | 1,842 | 1,656 | 150,000 |
| 12 meses | 1a | 3,558 | 3,363 | 144,000 |
| 12 meses | 2a | 3,115 | 2,926 | 144,000 |
| 12 meses | 3a | 2,863 | 2,726 | 144,000 |
| 12 meses | 5a | 2,582 | 2,512 | 144,000 |

*RMSE da taxa, p.p., origens mensais desde 2014. O Nelson-Siegel dinâmico (AR(1) dos fatores) perde para o passeio aleatório: o satélite mede a curva, não a projeta.*

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: passa se o ajuste de Nelson-Siegel da curva prefixada erra menos de 0,15 p.p. em média nos últimos 12 meses (o satélite mede, não projeta)

**Avaliação fora da amostra**

| Curva | Erro médio do ajuste (p.p., 12 meses) | Títulos no último mês |
|---|---|---|
| Prefixada | 0,06 | 9,00 |
| Real | 0,08 | 15,00 |

*O satélite mede a curva e o prêmio; a tentativa de projetar (Nelson-Siegel dinâmico, prêmio como previsor) perdeu para o passeio aleatório fora da amostra.*

## Método

Curvas prefixada (LTN e NTN-F) e real (NTN-B e NTN-B Principal) do último dia útil de cada mês,
ajustadas pelo modelo de Nelson-Siegel com decaimento fixo (Diebold e Li). O prêmio de prazo é a
taxa prefixada menos a Selic média esperada no horizonte, montada com a meta da Selic e as medianas
de fim de ano do Focus. A inflação implícita compara as curvas prefixada e real.

Projeção testada e descartada: o Nelson-Siegel dinâmico (AR(1) dos fatores) e o prêmio como
previsor das taxas perdem para o passeio aleatório fora da amostra. Os títulos com cupom entram pela
taxa interna de retorno, aproximação que achata um pouco a ponta longa.

## Fontes

- **tesouro_direto**: Tesouro Direto (Tesouro Transparente), taxas de compra, cópia local até 22/12/2026 (download falhou: falha ao baixar https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/precotaxatesourodireto.csv: <urlopen error [Errno 110] Connection timed out>)
- **selic**: BCB SGS 432, cópia local até 23/12/2026 (download falhou: SGS 432: resposta inválida em todas as tentativas)
- **focus**: BCB Focus (Olinda), medianas anuais da Selic e do IPCA

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| tesouro_direto | 2026-12-22 | 5781 |

*FPAS · satélite curva · só dados públicos.*

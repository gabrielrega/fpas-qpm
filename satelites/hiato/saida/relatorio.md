# Conjunto de estimativas do hiato

<span class='sub'>Edição 2027-01-01-3 · independente · vintage 2027-01-01-3 · gerada em 2027-01-01 12:09 UTC</span>

> O hiato do filtro do QPM está coerente com outras medidas?

## Destaques

- Hiato do 2026Q3: QPM +1,5%; faixa de −1,2% (Filtro HP) a +1,5% (QPM); mediana +0,3%
- O QPM está dentro da faixa e +1,3 p.p. da mediana
- Revisão RMS do hiato do QPM entre a hora e a amostra toda: 0,48 p.p.

![Hiato do produto por medida](grafico-1.png)

## Resultados

**Hiato do produto por medida**

| Medida | 2025Q2 | 2025Q3 | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 |
|---|---|---|---|---|---|---|
| QPM | 1,66 | 1,63 | 1,07 | 1,74 | 1,98 | 1,51 |
| QPM sem os fatores | 1,04 | 1,25 | 0,88 | 1,26 | 1,08 | 0,29 |
| Filtro HP | 0,48 | 0,55 | -0,05 | 0,25 | -0,14 | -1,25 |
| Utilização da capacidade | 1,05 | 0,73 | 0,20 | 0,56 | 0,95 | 0,95 |
| Desemprego (Okun) | 0,51 | 0,19 | -0,09 | -0,33 | -0,49 | -0,81 |
| Função de produção | 1,61 | 1,73 | 1,24 | 1,65 | 1,29 | 0,21 |
| Mínimo | 0,48 | 0,19 | -0,09 | -0,33 | -0,49 | -1,25 |
| Mediana | 1,04 | 0,99 | 0,54 | 0,91 | 1,01 | 0,25 |
| Máximo | 1,66 | 1,73 | 1,24 | 1,74 | 1,98 | 1,51 |

*%, com a base da vintage mais recente. Utilização da capacidade e desemprego na escala do hiato pela regressão no hiato HP.*

**Revisão das medidas**

| Medida | Revisão RMS (p.p.) | Correlação na hora × final |
|---|---|---|
| QPM | 0,48 | 0,99 |
| QPM sem os fatores | 1,83 | 0,78 |
| Filtro HP | 2,12 | 0,42 |
| Utilização da capacidade | 0,99 | 0,86 |
| Desemprego (Okun) | 1,78 | 0,49 |
| Função de produção | 2,00 | 0,73 |

*Medida calculada só com os dados até cada origem desde 2010Q4 contra a calculada com a amostra toda.*

## Avaliação

<span class='selo nao_passa'>não passa na avaliação</span> Critério: passa se, na hora, o hiato do QPM prevê a variação do núcleo da inflação em 4 trimestres melhor que a média histórica, fora da amostra

**Avaliação fora da amostra**

| Medida | RMSE | RMSE média | p (DM) | Origens |
|---|---|---|---|---|
| QPM | 1,88 | 1,84 | 0,79 | 45,00 |
| QPM sem os fatores | 2,22 | 1,84 | 0,11 | 45,00 |
| Filtro HP | 2,00 | 1,84 | 0,41 | 45,00 |
| Utilização da capacidade | 1,85 | 1,84 | 0,92 | 45,00 |
| Desemprego (Okun) | 2,26 | 1,84 | 0,26 | 45,00 |
| Função de produção | 2,02 | 1,84 | 0,54 | 45,00 |

*Núcleo em 12 meses aproximado pela média de 4 trimestres da variação anualizada; regressão do alvo no hiato na hora com os alvos já conhecidos em cada origem; sem origens ou alvos em 2020–21.*

## Método

Seis medidas do hiato do produto (%), com a base da vintage mais recente do QPM: o filtro do QPM
(função de produção, ADR 0084); o mesmo modelo sem observar desemprego, capacidade, capital e
força de trabalho; o filtro HP (λ = 1.600) no log do PIB; a utilização da capacidade (NUCI
da FGV) menos a média; e a desocupação menos a tendência HP (Okun). As duas últimas vão para a
escala do hiato pela regressão no hiato HP. A sexta é a função de produção (ADR 0069): estoque
líquido de capital do Ipea, prolongado pelo inventário perpétuo da FBCF em volume (participação de 0,4), utilização da
capacidade, força de trabalho e desocupação, com a produtividade, a força de trabalho e a desocupação
em tendências HP e a utilização na média. O painel mostra a faixa entre a menor e a maior.

Avaliação: em cada origem desde 2010T4, cada medida é calculada só com os dados até ali (na hora)
e prevê a variação do núcleo da inflação nos 4 trimestres seguintes por uma regressão estimada com
os alvos já conhecidos; referência, a média histórica. Também a revisão entre a medida na hora e a
final.

## Fontes

- **Base do QPM**: base.csv da vintage mais recente
- **FBCF**: BCB SGS 22113
- **PIB**: BCB SGS 22109
- **Ocupados**: BCB SGS 24379
- **Capital**: Ipeadata DIMAC12_CF_ELC_TOT12

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| vintage | 2026Q3 | 91 |

*FPAS · satélite hiato · só dados públicos.*

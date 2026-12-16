# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-15 · independente · dados até 15/12/2026 · gerada em 2026-12-16 12:05 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global?

## Destaques

- No trimestre, o real variou −11,06% (+ = apreciação): −7,39 p.p. de choques globais, −2,38 p.p. de domésticos e −1,29 p.p. de drift
- Risco doméstico: −1,68 p.p. no real e +0,16 p.p. no juro de 10 anos
- Em 365 dias: −7,05%, com −1,41 p.p. globais e +0,60 p.p. domésticos

![Real: variação acumulada em 365 dias e contribuições](grafico-1.png)

## Resultados

**Decomposição da variação do real**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | -1,68 | -1,41 | -0,18 | 0,25 |
| Política monetária doméstica | -0,70 | -0,95 | 0,78 | 0,91 |
| Política monetária dos EUA | -1,46 | -2,42 | -2,13 | -1,94 |
| Notícias macro dos EUA | -0,02 | -0,41 | -0,08 | 0,20 |
| Risco global | -4,25 | -3,00 | 0,20 | 0,74 |
| Termos de troca | -1,66 | -1,89 | 0,60 | 0,78 |
| Global (soma) | -7,39 | -7,72 | -1,41 | -0,23 |
| Doméstico (soma) | -2,38 | -2,35 | 0,60 | 1,16 |
| Drift | -1,29 | -1,54 | -6,24 | -5,97 |
| Variação observada | -11,06 | -11,61 | -7,05 | -5,04 |

*% (log); + = apreciação do real. Trimestre desde 30/09/2026. Média de 1000 sorteios; faixas de 90% no trimestre: Risco doméstico −7,63 a +1,77; Política monetária doméstica −4,03 a +1,45; Política monetária dos EUA −6,65 a +1,76; Notícias macro dos EUA −3,09 a +2,33; Risco global −10,30 a +0,51; Termos de troca −6,84 a +1,26.*

**Decomposição da variação do juro de 10 anos**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | 0,16 | 0,08 | 0,13 | 0,06 |
| Política monetária doméstica | -0,09 | -0,14 | 0,19 | 0,20 |
| Política monetária dos EUA | 0,05 | 0,05 | 0,23 | 0,21 |
| Notícias macro dos EUA | -0,14 | -0,15 | 0,12 | 0,05 |
| Risco global | 0,43 | 0,25 | 0,03 | -0,04 |
| Termos de troca | -0,07 | -0,13 | 0,06 | 0,03 |
| Drift | 0,01 | 0,01 | 0,05 | 0,05 |
| Variação observada | 0,35 | -0,03 | 0,81 | 0,57 |

*p.p. Juro prefixado de 10 anos interpolado na curva do Tesouro Direto.*

**Validação externa**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,537 | 44,4 | 4886 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,185 | 12,0 | 4064 |

*Correlação diária entre os choques estruturais médios e as variações dos índices de volatilidade (FRED).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| S | 2026Q4 | 5,51 | 5,48 a 5,55 | 51 de 63 dias observados; resto pelo último valor |
| RR_BAR | 2026Q4 | 7,08 | 6,33 a 7,79 | neutro de 6,93% +0,16 p.p. do risco doméstico no juro de 10 anos desde 30/09/2026 |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: validação externa: os choques de risco global sobem com o VIX e os de risco doméstico com o VXEWZ além do VIX (correlação positiva, t > 2)

**Avaliação fora da amostra**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,54 | 44,4 | 4886 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,18 | 12,0 | 4064 |

*Taxa de aceitação das rotações: 27,92%,*

## Método

Reprodução em Python do brl-decomp (Evans e Gomez, 2026, FMI WP/26/249). BVAR diário desde 2008
com seis variáveis em variação: juro prefixado de 10 anos (curva do Tesouro Direto), BRL/USD
(PTAX), S&P 500, Treasury de 10 anos, Ibovespa e termos de troca (cesta de futuros de commodities
ponderada pela pauta). Priori Minnesota por observações artificiais, quatro defasagens, 1.000
sorteios aceitos. Seis choques identificados por sinais no impacto: risco doméstico, política
monetária doméstica, política monetária dos EUA, notícias macro dos EUA, risco global e termos de
troca. A decomposição histórica soma, para cada choque, a convolução dos choques estruturais com a
resposta ao impulso em 60 dias; o resto é o drift.

Para o QPM, o satélite sugere o câmbio médio do trimestre corrente (PTAX observada e passeio
aleatório no resto) e o juro real neutro do trimestre (o do último trimestre do QPM mais o efeito
do risco doméstico sobre o juro de 10 anos desde então), um canal do prêmio de risco. Não depende
da projeção da casa.

## Fontes

- **PTAX**: BCB SGS 1
- **Treasury 10 anos**: FRED DGS10 (API)
- **Juro 10 anos Brasil**: Tesouro Direto (prefixados)
- **S&P 500**: Yahoo Finance ^GSPC
- **Ibovespa**: Yahoo Finance ^BVSP
- **BZ=F**: Yahoo Finance BZ=F
- **CT=F**: Yahoo Finance CT=F
- **HO=F**: Yahoo Finance HO=F
- **KC=F**: Yahoo Finance KC=F
- **LE=F**: Yahoo Finance LE=F
- **NG=F**: Yahoo Finance NG=F
- **SB=F**: Yahoo Finance SB=F
- **TIO=F**: Yahoo Finance TIO=F
- **ZC=F**: Yahoo Finance ZC=F
- **ZS=F**: Yahoo Finance ZS=F
- **ZW=F**: Yahoo Finance ZW=F
- **VIX**: FRED VIXCLS (API)
- **VXEWZ**: FRED VXEWZCLS (API)

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| ptax | 2026-12-15 | 4800 |
| us10y | 2026-12-14 | 16222 |
| br10y | 2026-12-15 | 5001 |
| sp500 | 2026-12-14 | 4808 |
| ibov | 2026-12-14 | 4733 |

*FPAS · satélite cambio · só dados públicos.*

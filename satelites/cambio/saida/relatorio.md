# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-16 · independente · dados até 16/12/2026 · gerada em 2026-12-17 02:47 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global?

## Destaques

- No trimestre, o real variou −10,75% (+ = apreciação): −7,19 p.p. de choques globais, −2,25 p.p. de domésticos e −1,31 p.p. de drift
- Risco doméstico: −1,59 p.p. no real e +0,14 p.p. no juro de 10 anos
- Em 365 dias: −5,68%, com −0,49 p.p. globais e +1,02 p.p. domésticos

![Real: variação acumulada em 365 dias e contribuições](grafico-1.png)

## Resultados

**Decomposição da variação do real**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | -1,59 | -1,33 | 0,23 | 0,35 |
| Política monetária doméstica | -0,66 | -0,74 | 0,79 | 0,94 |
| Política monetária dos EUA | -1,38 | -2,55 | -1,96 | -1,87 |
| Notícias macro dos EUA | 0,07 | -0,39 | 0,14 | 0,29 |
| Risco global | -4,24 | -2,98 | 0,59 | 0,74 |
| Termos de troca | -1,64 | -1,78 | 0,74 | 0,79 |
| Global (soma) | -7,19 | -7,71 | -0,49 | -0,05 |
| Doméstico (soma) | -2,25 | -2,07 | 1,02 | 1,29 |
| Drift | -1,31 | -1,53 | -6,21 | -5,97 |
| Variação observada | -10,75 | -11,31 | -5,68 | -4,73 |

*% (log); + = apreciação do real. Trimestre desde 30/09/2026. Média de 1000 sorteios; faixas de 90% no trimestre: Risco doméstico −7,06 a +1,51; Política monetária doméstica −3,70 a +1,26; Política monetária dos EUA −6,01 a +1,46; Notícias macro dos EUA −2,45 a +2,16; Risco global −9,97 a +0,14; Termos de troca −6,44 a +1,13.*

**Decomposição da variação do juro de 10 anos**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | 0,14 | 0,09 | 0,08 | 0,05 |
| Política monetária doméstica | -0,08 | -0,09 | 0,19 | 0,21 |
| Política monetária dos EUA | 0,06 | 0,09 | 0,24 | 0,22 |
| Notícias macro dos EUA | -0,16 | -0,12 | 0,10 | 0,04 |
| Risco global | 0,43 | 0,26 | -0,01 | -0,03 |
| Termos de troca | -0,06 | -0,08 | 0,08 | 0,04 |
| Drift | 0,01 | 0,01 | 0,05 | 0,05 |
| Variação observada | 0,35 | 0,15 | 0,73 | 0,57 |

*p.p. Juro prefixado de 10 anos interpolado na curva do Tesouro Direto.*

**Validação externa**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,537 | 44,5 | 4887 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,185 | 12,0 | 4065 |

*Correlação diária entre os choques estruturais médios e as variações dos índices de volatilidade (FRED).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| S | 2026Q4 | 5,51 | 5,48 a 5,54 | 52 de 63 dias observados; resto pelo último valor |
| RR_BAR | 2026Q4 | 6,49 | 5,81 a 7,13 | neutro de 6,35% +0,14 p.p. do risco doméstico no juro de 10 anos desde 30/09/2026 |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: validação externa: os choques de risco global sobem com o VIX e os de risco doméstico com o VXEWZ além do VIX (correlação positiva, t > 2)

**Avaliação fora da amostra**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,54 | 44,5 | 4887 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,18 | 12,0 | 4065 |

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
| ptax | 2026-12-16 | 4801 |
| us10y | 2026-12-15 | 16223 |
| br10y | 2026-12-15 | 5001 |
| sp500 | 2026-12-16 | 4810 |
| ibov | 2026-12-16 | 4735 |

*FPAS · satélite cambio · só dados públicos.*

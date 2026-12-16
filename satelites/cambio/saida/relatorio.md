# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-16 · independente · dados até 16/12/2026 · gerada em 2026-12-16 18:32 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global?

## Destaques

- No trimestre, o real variou −10,75% (+ = apreciação): −7,41 p.p. de choques globais, −2,06 p.p. de domésticos e −1,29 p.p. de drift
- Risco doméstico: −1,50 p.p. no real e +0,12 p.p. no juro de 10 anos
- Em 365 dias: −5,68%, com −0,31 p.p. globais e +0,73 p.p. domésticos

![Real: variação acumulada em 365 dias e contribuições](grafico-1.png)

## Resultados

**Decomposição da variação do real**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | -1,50 | -1,32 | 0,21 | 0,37 |
| Política monetária doméstica | -0,55 | -0,73 | 0,52 | 0,54 |
| Política monetária dos EUA | -1,60 | -2,56 | -1,61 | -1,45 |
| Notícias macro dos EUA | 0,50 | -0,06 | 0,54 | 0,68 |
| Risco global | -4,70 | -3,34 | 0,57 | 0,76 |
| Termos de troca | -1,61 | -1,80 | 0,19 | 0,23 |
| Global (soma) | -7,41 | -7,76 | -0,31 | 0,22 |
| Doméstico (soma) | -2,06 | -2,05 | 0,73 | 0,91 |
| Drift | -1,29 | -1,50 | -6,10 | -5,86 |
| Variação observada | -10,75 | -11,31 | -5,68 | -4,73 |

*% (log); + = apreciação do real. Trimestre desde 30/09/2026. Média de 1000 sorteios; faixas de 90% no trimestre: Risco doméstico −7,50 a +2,00; Política monetária doméstica −3,55 a +1,37; Política monetária dos EUA −6,80 a +1,78; Notícias macro dos EUA −2,42 a +3,10; Risco global −10,95 a +0,02; Termos de troca −7,04 a +1,27.*

**Decomposição da variação do juro de 10 anos**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | 0,12 | 0,07 | -0,03 | -0,07 |
| Política monetária doméstica | -0,13 | -0,15 | 0,21 | 0,22 |
| Política monetária dos EUA | 0,04 | 0,08 | 0,16 | 0,14 |
| Notícias macro dos EUA | -0,23 | -0,19 | -0,04 | -0,08 |
| Risco global | 0,52 | 0,31 | -0,05 | -0,07 |
| Termos de troca | -0,08 | -0,10 | -0,01 | -0,04 |
| Drift | 0,10 | 0,12 | 0,48 | 0,47 |
| Variação observada | 0,35 | 0,15 | 0,73 | 0,57 |

*p.p. Juro prefixado de 10 anos interpolado na curva do Tesouro Direto.*

**Validação externa**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,490 | 27,2 | 2345 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,165 | 8,1 | 2345 |

*Correlação diária entre os choques estruturais médios e as variações dos índices de volatilidade (FRED).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| S | 2026Q4 | 5,51 | 5,48 a 5,54 | 52 de 63 dias observados; resto pelo último valor |
| RR_BAR | 2026Q4 | 6,97 | 6,16 a 7,76 | neutro de 6,85% +0,12 p.p. do risco doméstico no juro de 10 anos desde 30/09/2026 |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: validação externa: os choques de risco global sobem com o VIX e os de risco doméstico com o VXEWZ além do VIX (correlação positiva, t > 2)

**Avaliação fora da amostra**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,49 | 27,2 | 2345 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,17 | 8,1 | 2345 |

*Taxa de aceitação das rotações: 29,89%,*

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
| ptax | 2026-12-16 | 2288 |
| us10y | 2026-12-14 | 16222 |
| br10y | 2026-12-15 | 5001 |
| sp500 | 2026-12-15 | 4809 |
| ibov | 2026-12-15 | 4734 |

*FPAS · satélite cambio · só dados públicos.*

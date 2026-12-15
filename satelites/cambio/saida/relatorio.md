# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-15 · independente · dados até 15/12/2026 · gerada em 2026-12-15 19:05 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global?

## Destaques

- No trimestre, o real variou −11,06% (+ = apreciação): −7,42 p.p. de choques globais, −2,35 p.p. de domésticos e −1,29 p.p. de drift
- Risco doméstico: −1,73 p.p. no real e +0,17 p.p. no juro de 10 anos
- Em 365 dias: −7,05%, com −1,45 p.p. globais e +0,63 p.p. domésticos

![Real: variação acumulada em 365 dias e contribuições](grafico-1.png)

## Resultados

**Decomposição da variação do real**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | -1,73 | -1,45 | -0,22 | 0,21 |
| Política monetária doméstica | -0,62 | -0,87 | 0,86 | 0,98 |
| Política monetária dos EUA | -1,49 | -2,46 | -2,17 | -1,98 |
| Notícias macro dos EUA | -0,06 | -0,45 | -0,12 | 0,16 |
| Risco global | -4,25 | -2,99 | 0,21 | 0,74 |
| Termos de troca | -1,63 | -1,86 | 0,64 | 0,81 |
| Global (soma) | -7,42 | -7,76 | -1,45 | -0,27 |
| Doméstico (soma) | -2,35 | -2,31 | 0,63 | 1,19 |
| Drift | -1,29 | -1,53 | -6,24 | -5,97 |
| Variação observada | -11,06 | -11,61 | -7,05 | -5,04 |

*% (log); + = apreciação do real. Trimestre desde 30/09/2026. Média de 1000 sorteios; faixas de 90% no trimestre: Risco doméstico −7,72 a +1,74; Política monetária doméstica −3,92 a +1,55; Política monetária dos EUA −6,63 a +1,71; Notícias macro dos EUA −3,14 a +2,38; Risco global −10,29 a +0,54; Termos de troca −6,75 a +1,24.*

**Decomposição da variação do juro de 10 anos**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | 0,17 | 0,10 | 0,15 | 0,08 |
| Política monetária doméstica | -0,07 | -0,12 | 0,21 | 0,22 |
| Política monetária dos EUA | 0,07 | 0,07 | 0,25 | 0,23 |
| Notícias macro dos EUA | -0,12 | -0,13 | 0,14 | 0,07 |
| Risco global | 0,43 | 0,26 | 0,03 | -0,03 |
| Termos de troca | -0,05 | -0,11 | 0,07 | 0,05 |
| Drift | 0,01 | 0,01 | 0,06 | 0,05 |
| Variação observada | 0,45 | 0,07 | 0,91 | 0,67 |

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
| RR_BAR | 2026Q4 | 7,07 | 6,33 a 7,80 | neutro de 6,90% +0,17 p.p. do risco doméstico no juro de 10 anos desde 30/09/2026 |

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
| us10y | 2026-12-11 | 16221 |
| br10y | 2026-12-14 | 5000 |
| sp500 | 2026-12-14 | 4808 |
| ibov | 2026-12-14 | 4733 |

*FPAS · satélite cambio · só dados públicos.*

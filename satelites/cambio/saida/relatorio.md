# Câmbio: global × doméstico

<span class='sub'>Edição 2026-12-14 · independente · dados até 14/12/2026 · gerada em 2026-12-15 11:41 UTC</span>

> O real se moveu por risco doméstico ou pelo dólar global?

## Destaques

- No trimestre, o real variou −10,75% (+ = apreciação): −7,20 p.p. de choques globais, −2,28 p.p. de domésticos e −1,27 p.p. de drift
- Risco doméstico: −1,68 p.p. no real e +0,17 p.p. no juro de 10 anos
- Em 365 dias: −6,58%, com −1,09 p.p. globais e +0,74 p.p. domésticos

![Real: variação acumulada em 365 dias e contribuições](grafico-1.png)

## Resultados

**Decomposição da variação do real**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | -1,68 | -1,41 | -0,04 | 0,25 |
| Política monetária doméstica | -0,60 | -0,79 | 0,78 | 1,01 |
| Política monetária dos EUA | -1,42 | -2,44 | -2,12 | -1,90 |
| Notícias macro dos EUA | -0,04 | -0,44 | -0,04 | 0,18 |
| Risco global | -4,17 | -2,94 | 0,39 | 0,81 |
| Termos de troca | -1,57 | -1,81 | 0,68 | 0,86 |
| Global (soma) | -7,20 | -7,63 | -1,09 | -0,05 |
| Doméstico (soma) | -2,28 | -2,20 | 0,74 | 1,26 |
| Drift | -1,27 | -1,53 | -6,23 | -5,94 |
| Variação observada | -10,75 | -11,36 | -6,58 | -4,72 |

*% (log); + = apreciação do real. Trimestre desde 30/09/2026. Média de 1000 sorteios; faixas de 90% no trimestre: Risco doméstico −7,62 a +1,80; Política monetária doméstica −3,87 a +1,55; Política monetária dos EUA −6,47 a +1,74; Notícias macro dos EUA −3,15 a +2,37; Risco global −10,18 a +0,54; Termos de troca −6,67 a +1,23.*

**Decomposição da variação do juro de 10 anos**

| Choque | Trimestre | 90 dias | 365 dias | No ano |
|---|---|---|---|---|
| Risco doméstico | 0,17 | 0,10 | 0,11 | 0,08 |
| Política monetária doméstica | -0,06 | -0,10 | 0,20 | 0,23 |
| Política monetária dos EUA | 0,06 | 0,07 | 0,24 | 0,22 |
| Notícias macro dos EUA | -0,11 | -0,12 | 0,12 | 0,08 |
| Risco global | 0,43 | 0,26 | 0,01 | -0,04 |
| Termos de troca | -0,05 | -0,10 | 0,07 | 0,05 |
| Drift | 0,01 | 0,01 | 0,06 | 0,05 |
| Variação observada | 0,45 | 0,13 | 0,81 | 0,67 |

*p.p. Juro prefixado de 10 anos interpolado na curva do Tesouro Direto.*

**Validação externa**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,537 | 44,4 | 4885 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,185 | 12,0 | 4063 |

*Correlação diária entre os choques estruturais médios e as variações dos índices de volatilidade (FRED).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| S | 2026Q4 | 5,51 | 5,47 a 5,55 | 50 de 63 dias observados; resto pelo último valor |
| RR_BAR | 2026Q4 | 6,76 | 6,03 a 7,48 | neutro de 6,59% +0,17 p.p. do risco doméstico no juro de 10 anos desde 30/09/2026 |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: validação externa: os choques de risco global sobem com o VIX e os de risco doméstico com o VXEWZ além do VIX (correlação positiva, t > 2)

**Avaliação fora da amostra**

| Teste | Correlação | t | Dias |
|---|---|---|---|
| Risco global × ΔVIX | 0,54 | 44,4 | 4885 |
| Risco doméstico × Δ(VXEWZ − VIX) | 0,18 | 12,0 | 4063 |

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
- **Juro 10 anos Brasil**: Tesouro Direto (prefixados), cópia local até 14/12/2026 (download falhou: <urlopen error [Errno 110] Connection timed out>)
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
| ptax | 2026-12-14 | 4799 |
| us10y | 2026-12-11 | 16221 |
| br10y | 2026-12-14 | 5000 |
| sp500 | 2026-12-14 | 4808 |
| ibov | 2026-12-14 | 4733 |

*FPAS · satélite cambio · só dados públicos.*

# Variáveis e unidades

Todas as séries do modelo são **trimestrais**. Dentro do modelo, níveis estão em 100·log e taxas em % a.a. com capitalização contínua; a interface mostra % a.a. comum ([ADR 0004](../adr/0004-taxas-em-capitalizacao-continua.md)).

## Séries do painel

| Variável | Significado | Unidade exibida | Frequência |
|---|---|---|---|
| `L_GDP_GAP` | Hiato do produto | % do potencial | trimestral |
| `DLA_GDP` | PIB dessazonalizado | % a.a., variação tri anualizada | trimestral |
| `D4L_GDP` | PIB | %, variação em 4 trimestres | trimestral |
| `DLA_GDP_BAR` | Crescimento potencial | % a.a. | trimestral |
| `DLA_PTF_BAR`, `DLA_CAP`, `DLA_FT_BAR` | Produtividade de tendência, estoque de capital e força de trabalho de tendência (desde a 1.40.0) | % a.a. | trimestral |
| `UNR_BAR` | Desemprego neutro | % | trimestral |
| `DLA_CPI` | IPCA dessazonalizado (IBGE) | % a.a., variação tri anualizada | trimestral |
| `D4L_CPI` | IPCA | %, 12 meses (média das 4 taxas tri anualizadas) | trimestral |
| `DLA_CPIX`, `D4L_CPIX` | Núcleo: industriais + serviços | % a.a. tri anualizada; % em 12 meses | trimestral |
| `DLA_CPIN` | Não-núcleo: alimentação no domicílio + administrados | % a.a., tri anualizada | trimestral |
| `D4L_CPI_TAR` | Meta percebida (Focus 3 anos à frente) | % | trimestral |
| `RS` | Selic | % a.a., média do trimestre | trimestral |
| `RR`, `RR_BAR`, `RR_GAP` | Juro real ex ante (expectativa 12 meses), neutro e hiato | % a.a.; p.p. | trimestral |
| `L_Z_GAP` | Hiato do câmbio real | % (alta = depreciação) | trimestral |
| `S` | Câmbio nominal | R$/US$, média do trimestre | trimestral |
| `PREM` | Prêmio de risco (ligado à dívida e ao primário desde a 1.10.0) | p.p. | trimestral |
| `SPR`, `SPR_GAP` | Spread médio das operações de crédito (SGS 20783, média do trimestre) e o hiato dele | p.p. | trimestral |
| `E12` | Focus: IPCA dos próximos 12 meses (mediana suavizada, média do trimestre) | % | trimestral |
| `PRIM_T`, `PRIM` | Primário do setor público consolidado em 12 meses (observado, + = superávit) e estrutural | % do PIB | trimestral, fim do trimestre |
| `IMP` | Impulso fiscal: queda do primário estrutural em 4 trimestres | p.p. do PIB | trimestral |
| `DIV` | Dívida bruta do governo geral (DBGG) | % do PIB | trimestral, fim do trimestre |
| `MCI` | Condições monetárias reais | índice (p.p.) | trimestral |
| `L_GDP_RW_GAP` | Hiato dos EUA | % do potencial (CBO) | trimestral |
| `DLA_CPI_RW` | CPI dos EUA | % a.a., variação tri anualizada | trimestral |
| `RS_RW` | Fed funds | % a.a., média do trimestre | trimestral |
| `BRENT`, `L_POIL` | Brent spot (EIA), média do trimestre; `L_POIL` = 100·log (desde a 1.25.0) | US$/barril; 100·log | trimestral |

## Variáveis tunáveis

Geradas de `qpm.modelo.TUNAVEIS`:

<!-- gerado:tunaveis -->

## Séries coletadas

Geradas de `qpm.dados.SGS` e `qpm.dados.FRED`. Frequência na fonte: mensal, salvo PIB do Brasil, PIB e potencial dos EUA (trimestrais) e Focus (diário). Na base, tudo é agregado por trimestre (média, ou produto das variações no caso dos preços), só com trimestres completos. No CPI dos EUA, um mês sem divulgação recebe a média dos dois anteriores ([ADR 0082](../adr/0082-cpi-dos-eua-sem-divulgacao.md)).

<!-- gerado:series -->

O câmbio real é bilateral: PTAX × CPI dos EUA / IPCA ([ADR 0018](../adr/0018-cambio-real-bilateral-e-nominal-por-identidade.md)). A amostra começa em 2004T1.

## Convenções da tabela anual

O painel mostra a tabela anual em duas definições (seletor *Definição do mercado* / *Do modelo*):

| Coluna | Definição do modelo | Definição do mercado (padrão) |
|---|---|---|
| PIB (%) | crescimento da média anual, sem ajuste sazonal (definição do IBGE, ADR 0081) | igual |
| IPCA (%) | dezembro sobre dezembro, dessazonalizado | igual |
| Selic (%) | média do 4º tri (Selic efetiva) | meta no fim do ano |
| Câmbio (R$/US$) | média do 4º tri | média da PTAX de dezembro |
| Médias anuais | — | Selic e câmbio, média do ano |
| Hiato médio (%) | média do ano | — |

O IPCA anual do modelo já é dezembro sobre dezembro: o IPCA tri anualizado é a soma das variações mensais dessazonalizadas, e a variação em 4 trimestres do 4º tri soma os 12 meses do ano (em 2006–2025, 0,02 p.p. de diferença para o IPCA oficial). Na definição do mercado, Selic e câmbio são estimados das médias trimestrais pelo bloco a jusante `blocos.mercado`, com erros históricos de 0,21 p.p. (Selic) e R$ 0,09 (câmbio). As comparações com o Focus só aparecem nessa definição, porque o Focus pergunta a meta no fim do ano e a média de dezembro.

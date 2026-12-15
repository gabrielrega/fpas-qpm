# ADR 0039 — Satélite de curva: Nelson-Siegel no Tesouro Direto e prêmio de prazo pelo Focus

- **Status:** Aceita (implementada na 1.12.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 4 (satélite "Curva de juros")

## Contexto

O roadmap previa a curva pela ETTJ da Anbima ou pelos swaps DI × pré. Os swaps saíram do SGS e a Anbima não tem série aberta simples. O Tesouro Direto publica todo dia, em dados abertos, as taxas dos títulos prefixados e indexados ao IPCA desde 2002.

## Decisão

- **Coleta:** `fpas.dados.tesouro_direto` baixa o arquivo do Tesouro Transparente e guarda só o último dia útil de cada mês dos títulos LTN, NTN-F, NTN-B e NTN-B Principal (`dados/cache/tesouro_direto.csv`).
- **Curvas:** Nelson-Siegel com decaimento fixo (Diebold e Li, 0,7308 por ano), por MQO em cada mês: prefixada com LTN e NTN-F, real com NTN-B e NTN-B Principal. Os títulos com cupom entram pela taxa interna de retorno no vencimento.
- **Prêmio de prazo:** taxa prefixada menos a Selic média esperada no prazo, montada com a meta da Selic e as medianas de fim de ano do Focus, interpoladas por mês.
- **Inflação implícita:** \((1+i)/(1+r) - 1\) nos prazos de 2 e 5 anos, ao lado do IPCA esperado no Focus.
- **Sem ponte:** o satélite mede; o prêmio vai para o bloco a jusante de juros de mercado ([ADR 0040](0040-juros-de-mercado-a-jusante.md)).
- **Critério:** erro médio do ajuste da curva prefixada abaixo de 0,15 p.p. nos últimos 12 meses (hoje, cerca de 0,08).

## Resultado

Em 14/12/2026: prefixado de 13,6% em 1 ano e 14,3% em 5; prêmio de prazo de 1,2 p.p. em 2 anos e 3,0 p.p. em 5, contra médias de 0,8 e 1,9 desde 2010; inflação implícita de 6,3% em 5 anos, contra 4,2% no Focus.

Projeções testadas fora da amostra (origens mensais desde 2014) e descartadas: o Nelson-Siegel dinâmico (AR(1) dos fatores) e o prêmio como previsor das taxas perdem para o passeio aleatório em 3, 6 e 12 meses, em todos os prazos.

## Alternativas

- **ETTJ da Anbima:** referência de mercado, mas sem série aberta simples para coleta automática.
- **Svensson (quatro fatores):** com poucos títulos por mês no Tesouro Direto (4 LTN e 5 NTN-F hoje), o quarto fator sobreajusta.
- **Selic esperada pelas reuniões do Copom (Focus por reunião):** mais precisa no curto prazo; fica para uma revisão.

## Consequências

- A ponta longa fica um pouco achatada pelos títulos com cupom; a inflação implícita inclui o prêmio de risco de inflação.
- Workflow `satelite-curva.yml`, dias úteis às 18h23; no laboratório, o satélite roda antes da rodada para o bloco a jusante ler a edição.

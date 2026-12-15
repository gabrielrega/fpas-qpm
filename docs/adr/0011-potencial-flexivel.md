# ADR 0011 — PIB potencial mais flexível

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.7.0

## Contexto

O modelo fechava o hiato rápido demais depois de recessões (2017–19): tratava a queda como hiato e projetava recuperação forte, com viés de cerca de 1,5 p.p. para cima no PIB em 4 trimestres.

## Decisão

Aumentar os desvios dos choques do PIB potencial: nível de 0,20 para 0,30 e crescimento de 0,15 para 0,30. O potencial passa a absorver parte das recessões.

## Alternativas

- **Filtro multivariado** com desemprego e capacidade ([ADR 0012](0012-filtro-univariado.md)): testado, projetou pior.
- **Modelo de função de produção**: mais trabalho; fica no roadmap como conferência do hiato.

## Consequências

- No pseudo-OOS, o erro do PIB em 4 trimestres caiu de 3,91 para 3,32 p.p. e a revisão do hiato (na hora × amostra toda) de 2,06 para 1,32 p.p.
- O hiato estimado fica menor em módulo nas recessões; o potencial, mais cíclico.

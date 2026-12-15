# ADR 0007 — Curto prazo por modelos próprios, sem Focus nem realizado automático

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.3.0 (retirada do bloco automático)

## Contexto

Junto com a meta percebida entrou, por engano, um bloco de curto prazo automático: IPCA dos próximos trimestres pelo Focus mensal e dados realizados, Selic e câmbio do trimestre corrente, como tunes da base. Isso cola a projeção no mercado e tira o papel do modelo.

## Decisão

A base do modelo não recebe tunes automáticos. O curto prazo vem de satélites próprios ([ADR 0015](0015-satelites-so-sugerem.md)), feitos depois, e choques fora do alcance da política monetária (custos, tarifas, guerras) entram pelo bloco de oferta e pelos satélites. A vintage 2026-12-14-3, gerada com o bloco automático, fica como registro.

## Alternativas

- **Manter o bloco com Focus e realizado**: rápido, mas a projeção vira a do mercado.
- **Só dados realizados do trimestre corrente**: menos grave, mas ainda decide pelo analista.

## Consequências

- O painel mostra os meses já divulgados do trimestre corrente como informação, não como tune.
- Até haver satélite para uma variável, o curto prazo dela é julgamento do analista.

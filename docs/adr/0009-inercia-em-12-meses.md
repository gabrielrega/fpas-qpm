# ADR 0009 — Inércia do núcleo pela inflação de 12 meses

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.5.0

## Contexto

Com a inércia pelo último trimestre, um trimestre atípico passava direto para a projeção: na vintage de 14/12, o núcleo ia de 4,8% no 3T26 para 3,9% no 4T26.

## Decisão

Inércia e repasse do choque de oferta na curva de Phillips usam a inflação de 12 meses do trimestre anterior (\(\pi^{x,4}_{t-1}\), \(\pi^{n,4}_{t-1}\)), como na indexação brasileira de contratos, aluguéis e salários.

## Alternativas

- **Último trimestre** (canônico): mais reativo, transmite ruído.
- **Média ponderada de defasagens**: mais parâmetros sem ganho claro.

## Consequências

- A transição do histórico para a projeção fica suave: o núcleo vai de 4,8% para 4,5% no 4T26.
- O teste de inflação ([ADR 0013](0013-ancoras-pelo-teste-fora-da-amostra.md)) comparou as duas versões fora da amostra.

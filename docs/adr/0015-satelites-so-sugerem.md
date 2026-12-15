# ADR 0015 — Satélites só sugerem tunes e replicam as skills

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.4.0, 0.8.0, 0.11.0

## Contexto

O curto prazo precisa de modelos próprios ([ADR 0007](0007-sem-curto-prazo-automatico.md)), mas a projeção da casa é decisão do analista. Já existiam pipelines testadas para o IPCA (skill `ipca-mensal`) e para o PIB (skill `nowcast-pib-trimestral`).

## Decisão

Modelos satélite rodam à parte, cada um com seu workflow, e publicam sugestões de tune com a avaliação fora da amostra ao lado. Nada entra sozinho na base: o analista aplica na interface, e o motivo do tune registra a fonte. Os satélites de IPCA e PIB são cópias das pipelines das skills; mudança de especificação vale para os dois lados.

## Alternativas

- **Integrar os modelos de curto prazo ao QPM**: o modelo cresce e perde transparência.
- **Aplicar as sugestões automaticamente**: volta ao problema do ADR 0007.
- **Reescrever os satélites do zero**: perde as pipelines já validadas.

## Consequências

- Duas cópias de cada especificação (skill e satélite) precisam andar juntas; a regra está no `CLAUDE.md`.
- A interface lê a saída de cada satélite; o roadmap prevê um formato único de saída.

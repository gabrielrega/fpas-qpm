# ADR 0019 — Núcleo com pesos fixos e dessazonalização própria

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.4.0

## Contexto

O núcleo do modelo (industriais + serviços) é montado a partir dos grupos do IPCA do BCB, cujos pesos mudam todo mês. O IBGE não publica esse agregado dessazonalizado.

## Decisão

Agregar industriais e serviços (e alimentação no domicílio e administrados, no não-núcleo) com pesos fixos de ago/2026, estimados pelo satélite de IPCA, em toda a amostra. Dessazonalizar o núcleo pelo pipeline (fatores aditivos sobre a média móvel centrada). O IPCA cheio usa o dessazonalizado do IBGE.

## Alternativas

- **Pesos variáveis no tempo**: mais preciso, mas exige a série de pesos por grupo.
- **Média dos núcleos do BCB**: sem a contrapartida do não-núcleo.
- **X-13 para o núcleo**: dependência externa no Actions.

## Consequências

- Pequena diferença entre o núcleo do modelo e o calculado com pesos correntes, maior no começo da amostra.
- O satélite de IPCA usa os mesmos pesos e fatores, para que a sugestão seja coerente com a série observada.

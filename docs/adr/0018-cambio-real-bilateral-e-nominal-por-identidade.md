# ADR 0018 — Câmbio real bilateral com os EUA; câmbio nominal por identidade

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-13
- **Origem:** 0.1.0

## Contexto

O modelo precisa de um câmbio real para a UIP e a Phillips, e o analista pensa e tuna o câmbio nominal R$/US$.

## Decisão

Câmbio real bilateral R$/US$: PTAX × CPI dos EUA / IPCA, média do trimestre. O câmbio nominal sai de uma identidade a partir do câmbio real e do diferencial de inflação, sem efeito sobre o resto do modelo; no histórico e no ponto de partida, vem da PTAX. O tune de câmbio nominal usa o choque da UIP.

## Alternativas

- **Câmbio real efetivo** (cesta de parceiros): mais completo, mas o bloco externo só tem os EUA.
- **Câmbio nominal como variável do modelo**: mais uma equação sem ganho de projeção.

## Consequências

- O câmbio nominal projetado depende da inflação relativa projetada.
- Um câmbio real efetivo pode entrar quando houver mais parceiros no bloco externo.

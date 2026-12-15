# ADR 0037 — Spread de crédito no modelo central

- **Status:** Aceita (implementada na 1.11.0); muda a equação das condições monetárias do [ADR 0001](0001-qpm-canonico-calibrado.md)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 4 (bloco central "Condições financeiras")

## Contexto

A política monetária chega ao hiato só pelo juro real. O crédito é o canal principal no Brasil, e o spread bancário responde à Selic com folga variável: a transmissão muda com o ciclo de crédito. Sem o spread, o modelo não usa a informação de 15 anos de dados mensais do BCB sobre o custo do crédito.

## Decisão

- Observável nova: spread médio das operações de crédito (SGS 20783, média do trimestre, desde 2011).
- Spread = tendência (passeio aleatório) + hiato; o hiato do spread é persistente (0,85) e sobe com o hiato do juro real (`c_spr` = 0,30 p.p. por p.p.).
- O hiato do spread entra nas condições monetárias da IS com peso `b6` = 0,10.
- O spread é tunável (choque do hiato do spread). Desvios dos choques do spread estimados pelo método do [ADR 0033](0033-desvios-dos-choques-estimados.md) (0,85 e 0,31); os demais mudaram pouco na reestimação e ficaram.

## Resultado

Teste de 15/12/2026 (origens desde 2012, sem alvos em 2020–21), erro quadrático médio em p.p.:

| | 1.10.0 | 1.11.0 |
|---|---|---|
| IPCA 4 / 8 trimestres | 2,34 / 3,01 | 2,34 / 3,01 |
| Selic 4 / 8 trimestres | 2,06 / 3,62 | 1,97 / 3,39 |
| PIB 4 / 8 trimestres | 3,16 / 3,05 | 3,16 / 3,07 |
| Cobertura de 70% a 4 tri, Selic | 68% | 74% |

O ganho vem da informação do spread sobre o hiato do juro real (e daí sobre o neutro), não do canal na IS: com `b6` = 0 a precisão é a mesma, e com 0,30 o PIB piora. Sem a ligação com o juro real (`c_spr` = 0), o ganho na Selic some; com 0,50, diminui.

## Alternativas

- **Spread fora do modelo, só no satélite:** perde o ganho na Selic.
- **Índice de condições financeiras no lugar do spread:** o ICF do satélite não ajudou a prever o hiato fora da amostra ([ADR 0038](0038-satelite-de-credito.md)), e mistura séries com amostras e revisões diferentes.
- **Peso maior do spread na IS:** piorou o PIB; o canal fica pequeno, à espera de mais amostra.

## Consequências

- Tunes no spread mexem pouco no hiato (`b6` pequeno); o efeito principal é na leitura do juro real.
- A decomposição por choques ganha o grupo Crédito.
- A série do spread começa em 2011: antes, o filtro roda sem ela.

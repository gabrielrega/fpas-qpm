# ADR 0038 — Satélite de crédito: repasse da Selic ao spread e índice de condições financeiras

- **Status:** Aceita (implementada na 1.11.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 4 (satélite "Crédito e condições financeiras")

## Contexto

Com o spread no modelo central ([ADR 0037](0037-spread-de-credito-no-modelo.md)), o analista precisa de uma trajetória de spread com fonte própria para os tunes de `SPR` e de uma leitura das condições financeiras além da Selic.

## Decisão

- **Dados:** SGS (spread 20783, ICC 25351, concessões 20631, inadimplência 21082, crédito/PIB 20622, Selic 4189, IPCA 433, IBC-Br 24364) e a Selic de fim de ano do Focus.
- **ICF:** primeiro componente principal de spread, inadimplência, crescimento real das concessões em 4 trimestres e variação do crédito/PIB em 4 trimestres, padronizados desde 2012 (+ = apertado). A parte além da Selic é o resíduo da regressão no juro real corrente e defasado.
- **Spread:** \(s_{t+h} - s_t = \beta_h\,(i_{t+h} - i_t)\), MQO sem constante por horizonte, sem 2020–21; \(\beta_h\) ≈ 0,6. A Selic vem do Focus (independente) ou da casa (condicionado).
- **Ponte:** sugere `SPR` para 8 trimestres, com banda de 90% pelo erro fora da amostra.

## Resultado

Fora da amostra desde 2015, condicional à Selic realizada, RMSE do spread em p.p.:

| Horizonte | 1 | 2 | 4 | 8 |
|---|---|---|---|---|
| Repasse da Selic | 0,76 | 1,24 | 2,17 | 2,91 |
| Passeio aleatório | 0,95 | 1,65 | 2,81 | 3,62 |

Testes que perderam para o passeio aleatório: regressões com constante (a queda do spread na amostra vira tendência), com a inadimplência e com a reversão à média de 3 anos.

O ICF além da Selic **não** melhorou a previsão do hiato do IBC-Br (RMSE pior em 1, 2 e 4 trimestres): fica como termômetro, sem ponte.

## Alternativas

- **Bolsa no ICF:** o Ibovespa saiu do SGS em 2019 e o Yahoo só está liberado para o câmbio ([ADR 0027](0027-satelite-cambio.md)).
- **Spread por segmento (pessoa física e jurídica, livres e direcionados):** mais detalhe, mas o modelo central usa o total; fica para uma versão que separe os canais.
- **Avaliação com a Selic esperada na época (Focus histórico):** mais justa que a Selic realizada; fica para a avaliação ex post das sugestões.

## Consequências

- A avaliação é condicional à Selic: o erro real depende também do erro da trajetória da Selic usada.
- Workflow `satelite-credito.yml`, dias úteis e depois de cada congelamento.

# ADR 0070 — Modelo de fatores no nowcast do PIB

- **Status:** Aceita (implementada na 1.30.0)
- **Data da decisão:** 2026-12-23
- **Origem:** item 7.18 do roadmap; complementa o [ADR 0028](0028-pib-segunda-variante-sem-skill.md)

## Contexto

As bridge equations completam os meses que faltam por um AR em cada indicador. Um modelo de fatores de frequência mista usa os indicadores juntos e trata os meses ausentes pelo filtro de Kalman. O IMFNow já entrava como comparação, mas com hiperparâmetros calibrados na amostra completa.

## Decisão

- Um fator mensal com dinâmica AR(2) para IBC-Br, PIM, PMC e PIB (`satelites/pib/fatores.py`), por máxima verossimilhança. Março a dezembro de 2020 ficam como ausentes.
- O modelo concorre à preferência pela regra que já existia: o menor RMSE ex-COVID no conjunto de informação atual. O preferido alimenta a sugestão de `DLA_GDP`.

## Resultados

RMSE em p.p. de QoQ, 61 trimestres ex-COVID, reestimado uma vez por ano, com os dados finais:

| Meses de informação | AR(1) | IBC-Br | Bridge v1 | Bridge v2 | Fatores |
|---|---|---|---|---|---|
| 1 | 0,88 | 0,71 | 0,70 | 0,69 | **0,64** |
| 2 | 0,88 | **0,54** | 0,57 | 0,58 | **0,54** |
| 3 | 0,88 | 0,47 | 0,48 | 0,47 | **0,46** |

Com 1 mês, bate as bridges v1 e v2 (p abaixo de 0,01) e o IBC-Br (p de 0,05). Com 2 meses, empata com o IBC-Br; com 2 e 3 meses, a diferença para as bridges não é significativa a 5%.

## Alternativas consideradas

- **Nove indicadores** (mais diesel, ciclo Otto, veículos, emplacamentos, carga de energia e confiança): pior em todos os casos, com 0,78, 0,72 e 0,69.
- **Só como comparação:** daria ao modelo um tratamento diferente do das bridges, sem motivo na avaliação.

## Consequências

- O preferido muda de bridge v2 para fatores com 1 mês de informação. No 2026T4, o nowcast passa de 0,17% para 0,20%.
- A rodada do satélite fica cerca de 15 segundos mais lenta.

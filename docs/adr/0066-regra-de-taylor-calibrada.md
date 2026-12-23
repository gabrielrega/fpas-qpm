# ADR 0066 — Regra de Taylor: estimada no teste, calibrada no modelo

- **Status:** Aceita (1.28.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7C do roadmap, item 7.12; confirma a escolha do [ADR 0046](0046-estimacao-conjunta.md)

## Contexto

Na 1.18.0 a regra de Taylor ficou calibrada por escolha. O item 7.12 pedia repetir o teste depois do r − g e decidir com os números lado a lado. O método é o do [ADR 0065](0065-r-menos-g-estimado.md): estimação conjunta com `g1`, `g2` e `g3` livres e avaliação recursiva.

## Resultado

| | Calibrada | Estimada | Desvio a posteriori |
|---|---|---|---|
| `g1` (suavização) | 0,80 | 0,87 | 0,02 |
| `g2` (núcleo esperado contra a meta) | 1,50 | 3,28 | 0,66 |
| `g3` (hiato) | 0,50 | 0,96 | 0,25 |
| Log-verossimilhança | −1933,8 | −1920,3 | |

O desvio é o da versão com r − g e ajuste da dívida também livres. Aqui os dados informam: a verossimilhança sobe 13,6 com três parâmetros. Mas `g2` depende da amostra: 2,2 com dados até 2012, 2,8 até 2018 e 3,3 desde 2020.

Erro quadrático médio, p.p. (p do teste de Diebold-Mariano):

| Origens 2012T4–2025T3 | Calibrada | Estimada |
|---|---|---|
| Selic 4 / 8 trimestres | 1,11 / 2,89 | 1,08 (0,56) / 3,01 (0,65) |
| PIB 1 / 4 / 8 trimestres | 0,85 / 2,99 / 3,06 | 0,91 (0,01) / 3,38 (0,17) / 3,26 (0,24) |
| IPCA 4 / 8 trimestres | 1,37 / 2,55 | 1,35 (0,24) / 2,58 (0,60) |

| Origens 2022T4–2025T3 | Calibrada | Estimada |
|---|---|---|
| Selic 4 / 8 trimestres | 1,30 / 3,80 | 1,35 / 4,08 |
| PIB 4 / 8 trimestres | 0,92 / 0,90 | 0,77 / 0,74 |
| IPCA 4 / 8 trimestres | 0,93 / 1,05 | 0,93 / 1,27 |

Na projeção de 23/12/2026 sem tunes, a regra estimada leva o hiato do 3º trimestre de 2026 de 0,5% para −0,3%, o IPCA de 2028 de 3,94% para 3,68% e a Selic do fim de 2028 de 12,0% para 11,7%.

## Decisão

A regra segue calibrada: `g1` = 0,80, `g2` = 1,50 e `g3` = 0,50. Decisão do Gabriel, com as duas opções lado a lado.

## Alternativas consideradas

- **Regra estimada:** descreve melhor o passado, mas não prevê melhor a Selic em 8 trimestres nem o IPCA, piora o PIB de 1 trimestre e muda a leitura do hiato de hoje por um parâmetro que ainda se move com a amostra.
- **Regra e r − g estimados juntos:** soma as perdas das duas; a Selic de 8 trimestres vai a 3,17.

## Consequências

- O BC do modelo reage menos à inflação do que o histórico sugere. Quem quiser uma reação mais forte usa tunes da Selic, com o satélite Copom como referência.
- Com `g2` em torno de 3,3 desde 2020, vale repetir o teste quando o ciclo atual terminar.
- O modelo e a base não mudam.

# ADR 0063 — BEER no filtro testado e mantido de fora

- **Status:** Aceita (1.26.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7A do roadmap, item 7.5

## Contexto

O filtro separa o câmbio real em equilíbrio (`L_Z_BAR`) e hiato só pelos dados do modelo. O item 7.5 pedia o BEER como medida ruidosa do equilíbrio:

`BEER = L_Z_BAR + W_BEER`, com `W_BEER = ρ·W_BEER{-1} + SHK_BEER`.

O teste cobre desvios do ruído de 12, 6 e 3 (100·log), sem persistência e com ρ = 0,9, nas origens 2012T4–2025T3 sem 2020–21, com o BEER reestimado em cada uma.

| Variante | Revisão do hiato do câmbio | Câmbio 4 tri | Câmbio 8 tri | Selic 8 tri | PIB 1 tri |
|---|---|---|---|---|---|
| Em uso | 1,57 | 12,74 | 20,06 | 3,23 | 1,07 |
| Ruído 12 | 1,90 | 12,49 | 19,66 | 3,37 | 1,14 |
| Ruído 6 | 3,62 | 12,45 | 19,42 | 3,57 | 1,28 |
| Ruído 3 | 5,78 | 12,90 | 19,63 | 3,76 | 1,42 |
| Persistente, 6 | 2,32 | 12,69 | 19,95 | 3,23 | 1,09 |
| Persistente, 3 | 3,96 | 12,67 | 19,73 | 3,26 | 1,12 |

Revisão: diferença média quadrática entre o hiato na hora e o final, %. O ganho no câmbio não é significativo (p de 0,23 ou mais), a revisão do hiato piora em todas as variantes, e o PIB de 1 trimestre piora em todas (p de 0,02 ou menos). O IPCA não muda.

## Decisão

O BEER fica fora do filtro. O modelo não muda, e o BEER continua como sugestão de `L_Z_BAR` para o analista.

## Alternativas consideradas

- **Ruído bem alto (12), com o maior ganho de câmbio por perda:** ainda piora o PIB e a revisão do hiato, em troca de um ganho não significativo.
- **Estimar o desvio do ruído na estimação conjunta:** as variantes já cobrem de quase nenhum peso a peso alto, e nenhuma melhora o conjunto.

## Consequências

- A base do modelo continua sem ler saída de satélite de câmbio e, portanto, sem ciclo ([mapa de dependências](../referencia/mapa-de-dependencias.md)).
- O item 7.11 (r − g) deixa de esperar por uma mudança no câmbio real de equilíbrio.
- O teste rodou fora do `main` sem alterar `qpm/modelo.py`: a equação de medida existe só em `analises/teste_cambio_7a.py`.

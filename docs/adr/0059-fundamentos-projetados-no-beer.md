# ADR 0059 — Fundamentos projetados no BEER: só como conferência

- **Status:** Aceita (1.26.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7A do roadmap, item 7.1

## Contexto

O BEER ([ADR 0048](0048-opcoes-de-projecao-do-cambio.md)) mantém os fundamentos no último valor. O item 7.1 pedia projetá-los com a casa e os satélites e sugerir `L_Z_BAR` em todos os trimestres. O teste (`analises/teste_cambio_7a.py`) usa 55 origens (2012T4–2026T2) e, no lugar da casa, que não existe no passado, a projeção do próprio QPM em cada origem.

| Fundamentos | RMSE 1 tri | 2 tri | 4 tri | 8 tri |
|---|---|---|---|---|
| Parados (em uso) | 4,63 | 8,77 | 14,65 | 20,64 |
| Realizados (teto do ganho) | 4,64 | 8,70 | 13,88 | 18,98 |
| Só juro real projetado | 4,64 | 8,84 | 14,62 | 21,18 |
| Só juro real, Selic e IPCA do Focus | 4,64 | 8,83 | 14,55 | 21,18 |
| Só ativos externos | 4,64 | 8,84 | 14,66 | 20,90 |
| Só produtividade | 4,64 | 8,97 | 15,74 | 24,69 |
| Todos projetados | 4,64 | 8,96 | 15,69 | 25,61 |
| *Câmbio real parado* | 4,12 | 8,41 | 14,18 | 20,56 |

RMSE do log do câmbio, %. Nem os fundamentos realizados dão ganho significativo (p = 0,12 em 4 trimestres e 0,38 em 8). A produtividade projetada piora (p = 0,01 em 4): o coeficiente dela, −4,4, transforma diferenças pequenas de crescimento em desvios grandes do equilíbrio.

## Decisão

- **As opções e as sugestões não mudam:** fundamentos parados e `L_Z_BAR` só no primeiro trimestre da projeção.
- **Modo condicionado no satélite de câmbio** (`satelites/cambio/condicionado.py`), **sem sugestões de tune**: projeta os fundamentos com a Selic, a inflação, o PIB e os EUA da casa, mostra a contribuição de cada um e compara o câmbio implícito com o da casa. A trajetória central usa juro real e ativos externos; a produtividade aparece como sensibilidade.
- **Regra contra ciclos.** Sem sugestões, o modo condicionado não fecha o ciclo casa → câmbio → casa. As transações correntes vêm da edição **independente** de contas externas, porque a condicionada usa o câmbio da casa.
- **Termos de troca parados:** o satélite de commodities projeta o IC-Br pelo passeio aleatório.

## Alternativas consideradas

- **Sugerir `L_Z_BAR` em todos os trimestres com os fundamentos projetados:** sem ganho fora da amostra e com um ciclo novo.
- **Sem modo condicionado:** mais simples, mas a pergunta sobre a coerência entre o câmbio e a Selic da casa ficaria sem resposta.
- **Limitar o coeficiente da produtividade:** seria calibrar para salvar o resultado.

## Consequências

- **O BEER não bate o câmbio real parado:** o passeio aleatório do câmbio real, só com o diferencial de inflação esperada, erra menos que o BEER em 1 trimestre (4,12 contra 4,63; p = 0,05) e empata em 4 e 8. O ganho do BEER sobre o passeio nominal vem do diferencial de inflação, e não da volta ao equilíbrio.
- O teste favorece o BEER: usa dados finais e parâmetros do QPM estimados com a amostra toda.
- O satélite de câmbio passa a rodar também depois de cada congelamento, e a edição diária registra a vintage usada (`dados.vintage`).

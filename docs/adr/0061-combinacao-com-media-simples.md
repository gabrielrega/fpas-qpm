# ADR 0061 — Combinação do câmbio continua a média simples

- **Status:** Aceita (1.26.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7A do roadmap, item 7.3

## Contexto

A combinação é a média simples de passeio aleatório, a termo e BEER ([ADR 0048](0048-opcoes-de-projecao-do-cambio.md)). O item 7.3 pedia pesos pelo inverso do erro quadrático, em janela móvel e por horizonte. Os pesos usam só erros de alvos já conhecidos em cada origem, com mínimo de 8.

| Combinação | RMSE 1 tri | 2 tri | 4 tri | 8 tri |
|---|---|---|---|---|
| Média simples (em uso) | 4,20 | 8,46 | 14,30 | 20,00 |
| Pesos por horizonte, janela de 20 | 4,19 | 8,47 | 14,47 | 19,73 |
| Pesos por horizonte, janela de 40 | 4,19 | 8,47 | 14,50 | 19,86 |
| Pesos únicos, janela de 20 | 4,20 | 8,47 | 14,33 | 20,13 |

O menor p contra a média simples é 0,12 (pesos por horizonte, 8 trimestres). Só com as 39 origens que têm pesos estimados em todos os horizontes, a conclusão é a mesma.

## Decisão

A média simples fica.

## Alternativas consideradas

- **Pesos por horizonte só em 8 trimestres**, onde o erro cai 0,3 p.p.: escolher o horizonte depois de ver o resultado seria sobreajuste.
- **Avaliar a combinação condicionada à trajetória da casa:** há poucas casas congeladas, todas de dezembro de 2026. Fica para quando houver histórico, com a avaliação ex post das sugestões aplicadas.

## Consequências

- Nada muda nas sugestões. O teste fica em `analises/teste_cambio_7a.py` (`--testes combinacao`).
- A combinação continua sendo a opção de menor erro em 4 e 8 trimestres entre as quatro publicadas, sem diferença significativa contra o passeio (p = 0,37 e 0,11).

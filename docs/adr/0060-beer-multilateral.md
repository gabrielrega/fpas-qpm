# ADR 0060 — BEER multilateral testado e não adotado

- **Status:** Aceita (1.26.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7A do roadmap, item 7.2

## Contexto

O BEER usual da literatura é estimado no câmbio efetivo real; o do satélite é bilateral, como o QPM ([ADR 0018](0018-cambio-real-bilateral-e-nominal-por-identidade.md)). O item 7.2 pedia comparar os dois.

O multilateral usa o câmbio efetivo real do BCB deflacionado pelo IPCA (SGS 11752), com os mesmos quatro fundamentos. A ponte para o bilateral é o câmbio efetivo real dos EUA (BIS, FRED RBUSBIS): a soma dos dois acompanha o câmbio real bilateral com desvio-padrão de 3,2%. Na projeção, o câmbio efetivo dos EUA fica parado.

| | ADF do resíduo | RMSE 1 tri | 2 tri | 4 tri | 8 tri |
|---|---|---|---|---|---|
| Bilateral (em uso) | −4,18 | 4,63 | 8,77 | 14,65 | 20,64 |
| Multilateral | −3,95 | 4,43 | 8,62 | 14,53 | 20,86 |

## Decisão

O BEER continua bilateral. O multilateral tem cointegração mais fraca, e as diferenças de erro não são significativas (p entre 0,10 e 0,73).

## Alternativas consideradas

- **Adotar o multilateral pelo erro menor em até 4 trimestres:** o ganho é de 0,1 a 0,2 p.p., sem significância, e acrescenta uma ponte e a hipótese de dólar global parado.
- **Fundamentos contra os parceiros comerciais, e não contra os EUA:** seria o par correto do câmbio efetivo, mas pede PIB, emprego e juro real de uma cesta de países.
- **Projetar o dólar global:** sem modelo próprio, qualquer trajetória seria premissa.

## Consequências

- A variante fica no teste (`--testes multilateral`). Vale repetir se houver fundamentos dos parceiros.
- Trocar o bilateral pelo multilateral na média simples reduz o RMSE de 14,30 para 14,16 em 4 trimestres (p = 0,12). É o melhor candidato, mas ainda sem evidência suficiente.

# ADR 0067 — Satélites de preços por grupo do IPCA

- **Status:** Aceita (implementada na 1.29.0)
- **Data da decisão:** 2026-12-23
- **Origem:** itens 7.13 a 7.15 do roadmap (adiados na Fase 2)

## Contexto

Na Fase 2, só alimentos bateu um AR(1). O satélite de IPCA projeta os quatro grupos com uma especificação comum, e o analista não tem fonte própria para o não-núcleo (`DLA_CPIN`) nem para separar serviços no núcleo (`DLA_CPIX`).

## Decisão

Três satélites sobre uma base comum (`satelites/precos_comum.py`), cada um com um grupo, em trimestres dessazonalizados e anualizados:

- **Alimentos:** o grupo no trimestre anterior e a variação do IC-Br agro em reais no trimestre e nos dois anteriores. O índice fica parado no último mês, e o que ele já subiu entra pelo carrego.
- **Administrados:** soma de dez itens e do resto do grupo, mês a mês. Energia pela bandeira tarifária e gasolina e diesel pelo preço de produtor da ANP ([ADR 0068](0068-bandeiras-e-preco-de-produtor.md)); plano de saúde pela última variação mensal, porque o IBGE dilui o reajuste da ANS em parcelas; os demais pela média do mesmo mês.
- **Serviços e salários:** média de uma curva de Phillips (inércia, Focus 12 meses, IGP-M em 12 meses, desemprego contra a média de 5 anos e salário mínimo) com os serviços do satélite de IPCA.

**Critério:** errar menos que o AR(1) e que o satélite de IPCA no mesmo grupo, 1 e 2 trimestres à frente, fora da amostra. Só quem passa sugere tunes.

**Sugestão:** o bloco do satélite de IPCA (não-núcleo ou núcleo), com o grupo trocado pelo do satélite. Lê a edição independente do IPCA, que não usa a casa: não há ciclo.

## Resultados

RMSE em p.p. anualizados, sem alvos em 2020–21, com os dados finais (não os da época):

| Grupo | Trimestres | Modelo | AR(1) | Satélite de IPCA | p contra o AR(1) | p contra o de IPCA |
|---|---|---|---|---|---|---|
| Alimentos (desde 2011T4) | 1 | 7,45 | 7,86 | 8,65 | 0,03 | 0,12 |
| | 2 | 7,97 | 8,27 | 8,87 | 0,19 | 0,03 |
| | 4 | 8,12 | 8,16 | 8,76 | 0,84 | 0,07 |
| Administrados (desde 2014T4) | 1 | 8,48 | 8,83 | 9,86 | 0,54 | 0,10 |
| | 2 | 6,88 | 7,42 | 7,74 | 0,35 | 0,09 |
| | 4 | 7,38 | 7,40 | 7,70 | 0,92 | 0,42 |
| Serviços (desde 2011T4) | 1 | 1,44 | 2,00 | 1,57 | 0,00 | 0,25 |
| | 2 | 1,58 | 2,24 | 1,74 | 0,01 | 0,28 |
| | 4 | 1,89 | 2,39 | 2,10 | 0,26 | 0,32 |

Os três passam no critério, mas ele olha só o erro médio. Contra o AR(1), a diferença é estatisticamente firme em serviços e, em 1 trimestre, em alimentos; em administrados, não é. As especificações foram escolhidas olhando esta mesma avaliação (cerca de 9 em alimentos e 25 em serviços), o que favorece os números. Em 4 trimestres, alimentos e administrados empatam com o AR(1).

## Alternativas consideradas

- **LSPA na previsão de alimentos:** piorou em todas as variantes. A produção das lavouras de mesa ficou como contexto.
- **Curva de Phillips sozinha em serviços:** 1,61 e 1,71 em 1 e 2 trimestres. Bate o AR(1), mas em 1 trimestre perde do satélite de IPCA.
- **Rendimento da PNAD em serviços:** piorou a previsão. O microdado do Caged não foi acessível no ambiente de trabalho.
- **Teto da ANS como previsão do plano de saúde:** só vale para planos individuais, e o IBGE o dilui. Ficou como tabela de contexto.
- **Combinar os três numa sugestão só:** esconderia a origem de cada número.

## Consequências

- **Um grupo por vez:** alimentos e administrados sugerem a mesma variável (`DLA_CPIN`), cada um com o outro grupo do satélite de IPCA. Aplicar os dois não soma os efeitos: o último substitui o anterior.
- **Mudança de imposto não é prevista:** cortes de ICMS ou de tributos federais, como em 2022, entram no erro dos administrados.
- O satélite de IPCA e a skill `ipca-mensal` não mudam.

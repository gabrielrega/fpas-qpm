# ADR 0076 — Sugestão única do não-núcleo, com alimentos e administrados

- **Status:** Aceita (implementada na 1.33.0)
- **Data da decisão:** 2026-12-23
- **Origem:** pedido do Gabriel
- **Substitui em parte:** [ADR 0067](0067-satelites-de-precos-por-grupo.md), na sugestão de alimentos e de administrados

## Contexto

Pelo [ADR 0067](0067-satelites-de-precos-por-grupo.md), os dois satélites sugeriam a mesma variável (`DLA_CPIN`), cada um com o outro grupo do satélite de IPCA. Aplicar os dois deixava só o último, sem aviso.

## Decisão

- A sugestão do não-núcleo sai só no satélite de administrados, com os dois grupos trocados: a base do satélite de IPCA mais as duas diferenças, ponderadas.
- A faixa de 90% trata os erros dos dois grupos como independentes.
- Alimentos entra se passou no próprio critério e usa o mesmo IPCA e a mesma edição do satélite de IPCA. Senão, a sugestão sai só com administrados e um aviso.
- O satélite de alimentos continua como produto, sem sugestão própria. O de administrados roda também depois dele.

## Resultados

Não-núcleo inteiro, tri anualizado, fora da amostra desde 2014T4, sem alvos em 2020–21 (`python -m analises.teste_nao_nucleo`). RMSE em p.p.:

| Trimestres | Os dois | Só alimentos | Só administrados | Satélite de IPCA | AR(1) |
|---|---|---|---|---|---|
| 1 | 6,40 | 6,77 | 6,57 | 7,05 | 6,26 |
| 2 | 5,45 | 5,60 | 5,52 | 5,69 | 5,46 |
| 4 | 5,57 | 5,47 | 5,74 | 5,60 | 5,47 |

- Em 1 e 2 trimestres, juntar os dois erra menos que usar um só e que o satélite de IPCA. As diferenças não são significativas (p de 0,22 ou mais contra o satélite de IPCA).
- **Nenhuma versão supera um AR(1) do próprio não-núcleo.** O critério do ADR 0067 vale por grupo; no agregado, os erros dos grupos se compensam, e o AR(1) fica difícil de bater.

## Alternativas consideradas

- **Manter as duas sugestões e avisar no painel:** o erro continuaria a um toque.
- **As três opções no painel (juntos, só um, só o outro):** mais linhas para o analista escolher, sem ganho na avaliação.
- **Não sugerir, porque não supera o AR(1):** a sugestão diz de onde vem o número, por item, e isso serve ao julgamento. A ressalva fica na ficha.

## Consequências

- Uma linha só de sugestão para o não-núcleo no painel. O satélite de IPCA continua sugerindo o IPCA cheio e o núcleo.
- Quem quiser só um dos grupos digita o tune.

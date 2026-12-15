# ADR 0017 — Avaliação ex post em três parcelas, recalculada a cada vintage

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.10.0

## Contexto

Sem avaliação, não se sabe se o julgamento da casa melhora ou piora a projeção do modelo, nem quanto do erro vem da revisão dos dados.

## Decisão

Para cada rodada congelada e cada trimestre já realizado, decompor o erro (realizado − casa) em julgamento (base − casa), revisão de dados (base refeita com o histórico revisto − base) e modelo e choques (realizado − base revista). A base revista usa a solução e os choques da vintage da rodada. A avaliação é recalculada a cada publicação e não fica no repositório. Cobre IPCA (12 meses e trimestral), PIB, Selic e câmbio.

## Alternativas

- **Erro simples (realizado − casa)**: não separa o analista do modelo.
- **Gravar a avaliação**: ficaria desatualizada a cada vintage.
- **Separar premissas externas como quarta parcela**: depende de registrar a origem de cada tune; previsto na Fase 0 do roadmap.

## Consequências

- As vintages precisam guardar as observáveis do filtro e os desvios dos choques (desde a 0.10.0).
- A primeira avaliação com conteúdo sai com o PIB do 4T26, em março de 2027.

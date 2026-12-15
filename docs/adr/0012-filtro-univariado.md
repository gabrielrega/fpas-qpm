# ADR 0012 — Filtro univariado; desemprego e capacidade fora do filtro

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.7.0; `analises/teste_filtro_multivariado.py`

## Contexto

Um filtro multivariado (lei de Okun com a PNAD Contínua emendada à PME e utilização da capacidade) costuma dar hiatos mais coerentes com o mercado de trabalho e mais estáveis na ponta.

## Decisão

Manter o filtro univariado (PIB e inflação, com potencial flexível) por priorizar a projeção do PIB. O bloco de desemprego e capacidade fica no modelo, com coleta em toda vintage, mas fora das observáveis. Um modelo mais robusto do hiato fica para depois.

## Alternativas

- **Filtro multivariado**: hiato mais coerente com o mercado de trabalho e mais estável na ponta, mas erro do PIB em 4 trimestres de 3,87 contra 3,32 p.p.

## Consequências

- As séries de trabalho e capacidade seguem coletadas e prontas para o teste de novo.
- O roadmap prevê um conjunto de estimativas do hiato para conferência.

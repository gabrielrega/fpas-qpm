# ADR 0016 — Premissas externas só dos EUA, por fontes oficiais

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.11.0

## Contexto

O bloco externo do modelo (hiato, CPI e fed funds dos EUA) precisava de trajetórias. O petróleo não está no modelo.

## Decisão

Satélite de premissas externas com as medianas do FOMC (Summary of Economic Projections) e o PIB potencial do CBO, via FRED: fed funds interpolado até as medianas de fim de ano e de longo prazo; CPI = PCE do FOMC + diferença média CPI − PCE dos últimos 10 anos; hiato acumulado pela diferença entre o crescimento do FOMC e o potencial do CBO. São premissas oficiais, sem avaliação fora da amostra.

## Alternativas

- **EUA e petróleo juntos**: exige o bloco de energia no modelo e uma trajetória pública do Brent (EIA); fica para o bloco de energia.
- **Curvas de mercado (futuros de fed funds)**: mais atualizadas, mas dados de mercado como premissa.

## Consequências

- O Brent e a energia seguem fora do modelo até a fase de energia do roadmap.
- A interface marca o satélite como "premissa oficial", e não como aprovado.

# ADR 0005 — Juro real ex ante pela inflação esperada para 12 meses

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.2.0

## Contexto

Na versão inicial, o juro real usava a inflação esperada para o trimestre seguinte. A série ficava volátil, porque herdava o ruído trimestral da inflação, e se afastava da medida usada no mercado e pelo BCB.

## Decisão

Juro real ex ante = Selic − inflação esperada para os próximos 12 meses (\(E_t\pi^4_{t+4}\)), no Brasil e nos EUA. O bloco de expectativas com credibilidade imperfeita foi considerado e deixado para depois.

## Alternativas

- **Expectativa do trimestre seguinte** (canônico): mais volátil.
- **Juro real pelo Focus** (Selic − Focus 12 meses): mistura dado de mercado dentro do modelo.
- **Bloco de expectativas com credibilidade imperfeita**: adiado.

## Consequências

- Na vintage de 14/12/2026, o desvio-padrão da variação trimestral do juro real caiu de 4,0 para 3,2 p.p. desde 2010; a projeção quase não mudou (IPCA 2027 de 2,29% para 2,33%).
- O juro real do modelo fica comparável ao juro real de mercado nas análises.

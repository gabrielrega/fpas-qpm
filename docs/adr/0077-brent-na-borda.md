# ADR 0077 — Brent na borda irregular com o trimestre em curso

- **Status:** Aceita (implementada na 1.34.0)
- **Data da decisão:** 2026-12-24
- **Origem:** revisão geral de código; complementa o [ADR 0043](0043-borda-irregular.md) e o [ADR 0056](0056-bloco-de-petroleo.md)

## Contexto

O Brent entrou no filtro depois da borda irregular e ficou entre as observáveis que esperam o trimestre fechar. Mas a série é diária: a média mensal existe desde o primeiro dia do mês, e o trimestre contava como fechado no primeiro dia do terceiro mês. Nos dois primeiros meses, os preços já conhecidos eram ignorados.

## Decisão

O Brent entra na borda como a Selic, o câmbio e o Focus: pela média dos meses disponíveis do trimestre, com o mês em curso pelos dias que já saíram. A vintage registra os meses usados em `borda.meses`.

## Alternativas consideradas

- **Esperar o trimestre fechar de fato:** coerente com a regra antiga, mas joga fora um preço diário conhecido.
- **Média dos dias, e não dos meses:** diferença pequena, e os trimestres fechados usam a média dos meses.

## Consequências

- O preço entra aos poucos, sem salto no terceiro mês. Na vintage 2026-12-24-6, ter ou não o Brent do trimestre muda o IPCA em 12 meses em 0,03 a 0,05 p.p. nos dois primeiros trimestres da projeção.
- Em dezembro de 2026 a projeção não muda: o trimestre já entrava, com os mesmos meses.

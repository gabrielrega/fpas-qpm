# ADR 0080 — PTAX do mês em curso na borda

- **Status:** Aceita (implementada na 1.37.0)
- **Data da decisão:** 2026-12-24
- **Origem:** revisão com a lente do analista, aprovada pelo Gabriel com os números do teste; complementa o [ADR 0043](0043-borda-irregular.md)

## Contexto

Na borda irregular, a Selic, o Focus e o Brent entram com o mês em curso, mas o câmbio só entrava com os meses fechados. Em 24/12/2026, o 4º trimestre valia 5,40 (média de outubro e novembro), com o dólar em 5,66 desde novembro.

## Decisão

O câmbio do trimestre em curso usa a PTAX diária (SGS 1) dos dias já publicados e repete a última cotação nos dias que faltam até o fim do trimestre (`qpm.dados.ptax_mensal`). A vintage registra a data da última cotação em `borda.meses.<trimestre>.ptax_ate`.

## Evidência

RMSE da média do trimestre, 2004–2026, %, por mês do trimestre (`python -m analises.teste_pib_anual_ptax`):

| Conta | 1º | 2º | 3º |
|---|---|---|---|
| Só meses fechados (até a 1.36.0) | sem dado | 2,87 | 1,58 |
| Meses com o mês em curso | 3,29 | 1,93 | 0,58 |
| Dias que faltam pela última cotação | 3,14 | **1,60** | **0,52** |

## Alternativas consideradas

- **Só a média dos dias publicados:** pior nos três meses.
- **Curva a termo no lugar da última cotação:** a diferença em até três meses é pequena perto do erro.

## Consequências

- Na adoção, o câmbio da base subiu R$ 0,09 em todo o horizonte; IPCA e Selic mudaram até 0,01 p.p.
- A base acompanha o dólar do dia: haverá mais vintages, e com diferenças pequenas.
- No primeiro mês, o valor é quase todo a última cotação, mas o filtro o trata como dado. O erro (3,1%) é bem menor que o de repetir o trimestre anterior (6,2%).

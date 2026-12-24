# ADR 0081 — PIB anual na definição do IBGE

- **Status:** Aceita (implementada na 1.37.0)
- **Data da decisão:** 2026-12-24
- **Origem:** revisão com a lente do analista, aprovada pelo Gabriel com os números do teste; fecha o ponto deixado em aberto no [ADR 0079](0079-dado-conhecido-na-tabela-anual.md)

## Contexto

O PIB do ano era o crescimento da média da série dessazonalizada. O número do IBGE, que o Focus projeta, é o da série sem ajuste. A diferença chegou a 0,4 p.p. e tem causa conhecida: o ajuste sazonal retira o dia a mais dos anos bissextos. A média dessazonalizada fica abaixo do IBGE nos bissextos (−0,38 em 2004, −0,32 em 2008, −0,29 em 2012, −0,20 em 2016, −0,27 em 2020, −0,40 em 2024) e acima no ano seguinte.

## Decisão

- Os trimestres publicados entram com o índice de volume sem ajuste (SIDRA 1620).
- Cada trimestre por sair é o mesmo trimestre do ano anterior vezes a variação em 4 trimestres da série dessazonalizada projetada.
- No 1º trimestre dos anos bissextos soma-se o efeito do dia a mais, que sai no ano seguinte. O efeito (cerca de 1% do trimestre) é reestimado a cada vintage por mínimos quadrados, desde 1999.
- A vintage grava `pib_ibge` (índice e efeito); a conta é igual em Python (`qpm.rodada.pib_do_ano`) e no painel.

## Evidência

RMSE da conversão, 2010–2025, p.p., por número de trimestres do ano já publicados. As variações dessazonalizadas são as finais: mede a conversão, não a projeção do PIB. O efeito do bissexto é estimado só com o passado (`python -m analises.teste_pib_anual_ptax`).

| Conta | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Média dessazonalizada (até a 1.36.0) | 0,22 | 0,22 | 0,22 | 0,22 |
| Encadeado, sem bissexto | 0,22 | 0,13 | 0,10 | 0,07 |
| Encadeado, com bissexto | **0,07** | 0,13 | 0,10 | 0,07 |

## Alternativas consideradas

- **Dias úteis e bissexto juntos:** ganho pequeno com o ano em curso (0,08 contra 0,13 com um trimestre publicado) e perda no ano seguinte; exigiria um calendário de feriados.

## Consequências

- A trajetória trimestral não muda. Na adoção, a base de 2028 foi de 1,9% para 2,1%, e a de 2029, de 2,1% para 1,8%.
- O PIB nominal e a demanda de energia usam o PIB anual e acompanham a mudança.
- Os componentes do PIB por demanda e oferta continuam na média dessazonalizada; já não somavam o PIB.
- O leque do PIB anual segue calculado na série dessazonalizada; a diferença é pequena.
- Vintages e rodadas antigas não têm o campo e seguem com a conta antiga.

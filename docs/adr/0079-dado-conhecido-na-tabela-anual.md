# ADR 0079 — O dado conhecido substitui a estimativa na tabela anual

- **Status:** Aceita (implementada na 1.35.0)
- **Data da decisão:** 2026-12-24
- **Origem:** revisão com a lente do analista, a pedido do Gabriel; complementa as definições de `blocos.mercado`

## Contexto

Nas definições do Focus, a Selic de fim de ano e o câmbio de dezembro eram sempre estimados das médias trimestrais do modelo, mesmo com o dado publicado. Em 24/12/2026, a casa mostrava Selic de 13,59% em 2026, com a meta já decidida em 13,75%, e dólar de dezembro em 5,51, com a PTAX em 5,66. O passado tinha o mesmo problema, com o rótulo "realizado": Selic de 11,62% em 2024 (foi 12,25%), dólar de 5,94 (6,10) e PIB de 3,0% (3,4% no IBGE, sem ajuste sazonal).

O IPCA do ano podia ainda exigir um dezembro improvável sem que nada avisasse.

## Decisão

- A vintage grava `mercado_conhecido` (`qpm.dados.mercado_conhecido`): por ano, a meta Selic em 31/12 (SGS 432; no ano corrente, só depois do último Copom, quando a série já vai até o fim do ano), a PTAX média de dezembro (SGS 1; com o mês em curso, os dias que faltam repetem a última cotação) e, nos anos fechados, o PIB do IBGE (SIDRA 5932).
- Esses valores entram no lugar da estimativa em `anual_mercado`, em Python e no painel. O painel e o relatório mostram "já conhecido" em vez da faixa de incerteza.
- Com até três meses por sair, o painel e o relatório mostram quanto a projeção do IPCA exige deles, contra a média dos dez anos anteriores (`blocos.mercado.ipca_exigido`), e avisam acima de um desvio-padrão.

## Alternativas consideradas

- **Levar esses dados ao filtro:** a Selic, o câmbio e o IPCA já entram pela borda (ADR 0043). A meta e a média de dezembro são outras definições, só da tabela.
- **Impor o IPCA mensal na base:** contraria o ADR 0007, que deixa o curto prazo com os satélites. O aviso mostra a inconsistência e deixa a decisão com o analista.

## Consequências

- A projeção trimestral não muda. Mudam só as colunas anuais nas definições do Focus.
- Um tune de Selic ou câmbio no 4º trimestre não altera o que já se sabe do fim do ano.
- Rodadas e vintages antigas não têm o campo e seguem com a estimativa.
- O PIB projetado continua sendo o crescimento da média dessazonalizada, que diferiu do número do IBGE em 0,4 p.p. em 2024 e 0,3 p.p. em 2025. Fica em aberto.

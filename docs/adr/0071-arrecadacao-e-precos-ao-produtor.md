# ADR 0071 — Arrecadação pela elasticidade ao PIB nominal e IPP por categoria

- **Status:** Aceita (implementada na 1.30.0)
- **Data da decisão:** 2026-12-23
- **Origem:** item 7.18 do roadmap; complementa o [ADR 0036](0036-contas-fiscais-a-jusante.md)

## Contexto

Duas pendências dependiam de fontes sem acesso aberto no ambiente de trabalho: a receita do Resultado do Tesouro Nacional e o IPA por estágio de processamento, da FGV.

## Decisão

- **Arrecadação federal** (`blocos/contas_fiscais.py`): total da análise mensal da Receita Federal, anual desde 1995. A variação anual é a elasticidade vezes a variação do PIB nominal, sem constante. No ano em curso, vale o acumulado divulgado mais o resto do ano anterior corrigido pela elasticidade.
- **Preços ao produtor** (`satelites/igp`): IPP do IBGE por categoria econômica no lugar do IPA por estágio, só como acompanhamento.

## Resultados

- **Elasticidade:** 1,11, com erro-padrão de 0,07, de 2001 a 2025. Não se distingue de 1 a 10%.
- **Erro fora da amostra, 1 ano, 2010–25, com o PIB nominal conhecido:** 3,7 p.p., contra 3,8 com elasticidade 1. A diferença é irrelevante: o erro vem de mudanças de imposto, receitas atípicas e do ano de 2020.
- **IPP nos bens industriais do IPCA:** nenhuma das 16 combinações de categoria e defasagem bate o AR(1) de forma significativa, com cerca de 20 origens.

## Alternativas consideradas

- **Regressão com constante:** elasticidade de 1,41 e constante de −3,3, com erro parecido (3,6 p.p.). Implica queda da receita em % do PIB quando o PIB nominal cresce menos de 8%, que é o caso da projeção.
- **Mover o primário do modelo pela arrecadação:** o primário já reage ao hiato no bloco fiscal. Ligar os dois contaria o ciclo duas vezes.

## Consequências

- **Não é a receita do governo central:** a arrecadação é bruta de transferências a estados e municípios e não inclui dividendos nem concessões recebidos fora do Darf.
- **Medidas anunciadas não entram:** o analista ajusta fora do bloco.
- As duas séries aparecem no painel e no relatório da rodada a partir da primeira vintage da 1.30.0.

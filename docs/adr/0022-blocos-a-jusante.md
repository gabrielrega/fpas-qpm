# ADR 0022 — Blocos a jusante: contas sobre a projeção, sem retroalimentação

- **Status:** Aceita (implementada na 1.2.0)
- **Data da decisão:** 2026-12-15
- **Origem:** revisão do roadmap dos satélites

## Contexto

A consultoria precisa entregar mais variáveis do que o QPM projeta: PIB nominal, desemprego, contas fiscais, demanda de energia, conta corrente, e os números nas definições do mercado (IPCA dezembro sobre dezembro, Selic e câmbio de fim de ano). Pôr tudo isso dentro do modelo o deixaria grande, lento para o navegador e difícil de calibrar. Fazer essas contas à mão, fora do FPAS, quebra a coerência com a projeção da casa e não deixa registro.

## Decisão

Criar **blocos a jusante**: funções puras que recebem a projeção trimestral (base ou casa) e devolvem tabelas derivadas, sem alterar a projeção.

- Ficam em `blocos/<nome>/`, com docstrings, testes com projeção sintética e página na referência.
- Rodam em Python na rodada automática (sobre a base) e no congelamento (sobre a casa); o resultado vai para o arquivo congelado, para o relatório e para a aba da rodada no painel. A montagem no navegador não os recalcula a cada tune, salvo os de pura conversão (definições de mercado), que entram também em `site/motor.js` com teste de paridade.
- Podem usar saídas de satélites (por exemplo, o perfil mensal do IPCA para o IPCA dezembro sobre dezembro).
- **Sem retroalimentação:** se uma variável a jusante passar a importar para o modelo (a dívida para o prêmio de risco, o desemprego para o hiato), ela sai do bloco a jusante e vira bloco central, com teste em `lab/*` e ADR próprio.

## Alternativas

- **Tudo no QPM**: coerência total, mas modelo grande, mais parâmetros sem dados para calibrar e conta pesada no navegador.
- **Planilhas fora do FPAS**: flexível, mas sem registro, sem avaliação e com risco de divergir da casa.
- **Blocos a jusante também no navegador, a cada tune**: melhor experiência na montagem, mas duplica muito código em JavaScript; fica só para as conversões simples.

## Consequências

- O congelamento passa a gravar, além da projeção, as tabelas dos blocos a jusante; a avaliação ex post pode passar a cobrir essas variáveis.
- O primeiro bloco (definições de mercado) resolve a diferença de definição entre a casa e o Focus nas comparações do painel e do relatório.
- Cada bloco declara suas entradas; um teste garante que nenhum bloco escreve na projeção.

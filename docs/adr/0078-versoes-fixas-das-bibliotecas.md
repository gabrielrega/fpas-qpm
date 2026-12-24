# ADR 0078 — Versões fixas das bibliotecas

- **Status:** Aceita (implementada na 1.34.1)
- **Data da decisão:** 2026-12-24
- **Origem:** revisão geral de código, a pedido do Gabriel

## Contexto

O `requirements.txt` só tinha versões mínimas, e cada execução do Actions instalava a mais recente. Uma versão nova de numpy, scipy, statsmodels ou pandas poderia mudar uma estimação, ou quebrar a coleta, sem nenhuma mudança no repositório. As vintages guardam dados e código, mas não com que bibliotecas foram feitas.

## Decisão

- `requirements.in` e `requirements-docs.in` declaram o que o projeto usa diretamente. `requirements.txt` e `requirements-docs.txt` são gerados deles pelo `uv` e fixam todas as bibliotecas, inclusive as indiretas.
- As versões iniciais são as que o Actions instalava em 24/12/2026, para nenhum número mudar.
- A atualização é manual, com testes e comparação da projeção ([guia](../guias/atualizar-bibliotecas.md)).

## Alternativas consideradas

- **Fixar só as diretas:** as indiretas continuariam mudando.
- **Atualização automática (Dependabot):** os testes não veem mudanças pequenas nos números; melhor atualizar de propósito.
- **Imagem de contêiner:** fixaria também o sistema, com mais manutenção do que o ganho justifica.

## Consequências

- O commit de uma vintage diz também com que bibliotecas ela foi feita.
- Correções de segurança e adaptações às fontes não chegam sozinhas. O `yfinance` é o caso a vigiar.
- O Python fica fixo na série 3.12, sem fixar a revisão.

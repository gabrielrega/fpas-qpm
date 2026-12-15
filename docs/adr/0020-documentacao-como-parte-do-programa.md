# ADR 0020 — Documentação como parte do programa

- **Status:** Aceita
- **Data da decisão:** 2026-12-15
- **Origem:** 1.1.0

## Contexto

O projeto cresceu rápido (doze versões em dois dias) e as decisões estavam espalhadas no CHANGELOG, nos comentários e nas conversas. Sem documentação atualizada, ninguém além do autor consegue revisar o modelo, e o próprio autor perde o fio.

## Decisão

Documentação no padrão Diátaxis em `docs/` (tutorial, guias, referência e explicação, com a nota técnica do modelo), ADRs numerados em `docs/adr/`, docstrings no estilo NumPy em todas as funções públicas, com unidades e frequência, e site em MkDocs com mkdocstrings publicado junto ao painel, em `/docs/`. Tabelas de calibração, choques, equações e tunáveis são geradas do código no build. Toda mudança no programa atualiza a documentação no mesmo commit; testes acusam docstring ou descrição faltando, e o build é estrito.

## Alternativas

- **README e CHANGELOG só**: não cabem a nota técnica nem as decisões.
- **Sphinx**: mais poderoso para API, mais pesado para o resto do conteúdo.
- **Wiki do GitHub**: fora do controle de versão do código.

## Consequências

- Cada commit de modelo leva docstrings, página afetada, ADR (se for decisão) e CHANGELOG.
- A assinatura da vintage passa a ignorar documentação ([ADR 0003](0003-vintages-imutaveis.md)).
- O deploy do painel também constrói a documentação.

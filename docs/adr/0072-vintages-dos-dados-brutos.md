# ADR 0072 — Vintages dos dados brutos pelo histórico do git

- **Status:** Aceita (implementada na 1.30.0)
- **Data da decisão:** 2026-12-23
- **Origem:** item 7.19 do roadmap, pendência da Fase 0; complementa o [ADR 0003](0003-vintages-imutaveis.md)

## Contexto

Cada vintage guarda a base trimestral, mas não as séries brutas. Sem elas, não dá para refazer uma avaliação com os dados como eram em cada data. As cópias locais (`dados/cache`) somam cerca de 6 MB e há várias vintages por dia: copiá-las em cada uma multiplicaria o repositório.

## Decisão

- O commit de cada vintage e edição já leva as cópias locais, e o git guarda todas as versões sem repetir as iguais. A vintage passa a registrar em `brutos.json` o identificador git de cada arquivo.
- `fpas.brutos` recupera os dados: `ler` devolve uma série, e `restaurar` (ou `python -m fpas.brutos <alvo> --saida DIR`) grava todas.
- Vintages anteriores e edições dos satélites usam o commit que as gravou, sem manifesto.

## Alternativas consideradas

- **Arquivo compactado por vintage:** simples, mas com mais de 1 MB por vintage.
- **Armazenamento externo:** outra dependência e outra credencial, sem ganho.

## Consequências

- **Cobertura:** vale para trás, até quando as cópias passaram a entrar nos commits. Conferido na vintage 2026-12-14-8 (151 arquivos).
- **Depende do histórico completo:** não reescrever o histórico do main. Num clone raso, é preciso `git fetch --unshallow`.
- **Limite:** guarda os dados desde que o projeto existe, não as revisões anteriores a ele. Avaliações em tempo real de anos passados continuam com os dados finais.

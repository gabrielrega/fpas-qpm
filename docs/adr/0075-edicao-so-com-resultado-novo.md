# ADR 0075 — Edição de satélite só com resultado novo

- **Status:** Aceita (implementada na 1.32.0)
- **Data da decisão:** 2026-12-23
- **Origem:** pedido do Gabriel; complementa o [ADR 0021](0021-satelites-como-produtos-independentes.md) e o [ADR 0047](0047-fechamento-da-revisao.md)

## Contexto

As saídas dos satélites são a maior parte do histórico do git: 16,8 de cerca de 21 MB em 23/12/2026, contra 2,0 dos dados brutos. Qualquer mudança em `fpas/` regravava as edições dos mais de vinte satélites, com relatório e gráficos. Comparadas entre si, muitas só diferiam na hora, na mensagem de erro de um download ou no último algarismo dos números.

## Decisão

- **Dado novo** (a `chave` mudou): grava, como antes.
- **Código novo** (`--forcar`, no push): recalcula e só grava se o resultado mudou. Conta como resultado o que o leitor vê: resumo, tabelas, gráficos, avaliação, avisos, sugestões e dados, com tolerância de 1e-8 nos números. As fontes também contam, sem a mensagem de erro.
- **Relatório ou ficha novos:** gravam, porque mudam os arquivos. A edição guarda a assinatura dos dois em `relatorio`.
- **Hiato:** a chave passa a ser a assinatura dos dados usados, e não o nome da vintage. Uma vintage nova com a mesma base não gera edição.

## Alternativas consideradas

- **Não versionar relatórios e gráficos, e gerá-los na publicação:** cortaria mais, mas o relatório de cada edição deixaria de ser um registro.
- **DVC ou Git LFS:** exigem outro armazenamento, para um volume que o git comporta.
- **Arredondar os números na gravação:** mudaria o que se publica.

## Consequências

- A data de uma edição é a do último resultado novo, não a da última execução. Para saber se o satélite rodou, vale o Actions.
- Menos edições também significam menos rodadas automáticas e menos vintages.
- A primeira execução de cada satélite na 1.32.0 ainda grava, por causa do campo novo.

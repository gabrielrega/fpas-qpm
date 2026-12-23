# Arquitetura do FPAS

O FPAS (*Forecasting and Policy Analysis System*) da consultoria organiza a projeção da casa em torno de um modelo central, o QPM, alimentado por dados públicos, condicionado pelo julgamento do analista e conferido depois contra o que aconteceu. Esta página explica como as peças se encaixam e por quê.

## O fluxo

```mermaid
flowchart LR
  F[BCB SGS · IBGE SIDRA · FRED · Focus] --> R[qpm.rodada<br/>filtro + base do modelo]
  R --> V[(vintages/<br/>AAAA-MM-DD)]
  S[Satélites<br/>independentes] -->|sugestões de tune| P
  S --> RS[Relatórios dos satélites]
  H -->|premissas da casa| S
  V --> P[Painel no GitHub Pages<br/>montar a projeção]
  P -->|arquivo da rodada| C[qpm.congelar<br/>sobre a vintage de base]
  C --> H[(rodadas/<br/>projeção da casa)]
  H --> A[qpm.avaliar<br/>avaliação ex post]
  H --> B[blocos a jusante]
  V --> A
  H --> P
```

1. **Rodada automática.** Duas vezes por dia útil, o GitHub Actions baixa os dados, monta a base trimestral, filtra hiatos e tendências e projeta o cenário base do modelo, sem julgamento. Só grava uma vintage quando os dados ou o código do modelo mudam ([ADR 0003](../adr/0003-vintages-imutaveis.md)).
2. **Satélites.** Modelos próprios rodam à parte, cada um no seu ritmo (quando sai um IPCA, um indicador do PIB, uma reunião do FOMC). Funcionam sozinhos, com relatório e página próprios, e podem ser refeitos condicionados à projeção da casa. Para o QPM, publicam sugestões de tune; nada entra sozinho na base ([ADR 0015](../adr/0015-satelites-so-sugerem.md), [ADR 0021](../adr/0021-satelites-como-produtos-independentes.md)).
3. **Montagem.** No painel, o analista parte da base, aplica sugestões e tunes próprios e vê a projeção refeita na hora, no navegador. O motor em JavaScript repete a conta do Python; um teste garante que as duas dão o mesmo resultado ([ADR 0002](../adr/0002-nuvem-actions-pages-motor-duplicado.md)).
4. **Congelamento.** O analista envia a rodada como um arquivo em `rodadas/`. O commit registra quem fez. O Actions refaz a conta em Python sobre a vintage de base, para que o resultado não mude quando os dados forem revistos, e gera o relatório.
5. **Blocos a jusante.** Contas derivadas da projeção (por ora, as definições do Focus: meta Selic no fim do ano e câmbio de dezembro) rodam na rodada e no congelamento, sem voltar para o modelo ([ADR 0022](../adr/0022-blocos-a-jusante.md)).
6. **Avaliação ex post.** A cada vintage nova, cada projeção da casa é comparada com o realizado, com o erro decomposto em julgamento, revisão de dados e modelo ([ADR 0017](../adr/0017-avaliacao-ex-post-em-tres-parcelas.md)). As sugestões de satélite aplicadas são comparadas com a base do modelo nos mesmos trimestres.

Quem alimenta quem, variável por variável, e onde pode haver ciclo: [mapa de dependências](../referencia/mapa-de-dependencias.md).

## Por que assim

- **Registro.** Vintages e rodadas nunca são editadas. Sem isso não há como separar, depois, o que foi erro do modelo, do analista ou dos dados.
- **Julgamento explícito.** O analista não edita números da projeção: ele fixa variáveis, e o modelo diz qual choque isso exige e quanto ele é provável. O motivo de cada tune fica gravado.
- **Sem servidor.** Tudo roda no GitHub (Actions e Pages). O painel é estático; a conta da projeção cabe no navegador porque a forma reduzida do modelo é pequena.
- **Só dados públicos.** É regra da consultoria: nenhuma série, premissa ou trabalho interno de terceiros entra no modelo ou nos satélites.

## Onde fica cada coisa

| Pasta | Conteúdo |
|---|---|
| `qpm/` | Modelo, motor, coleta, rodada, congelamento, avaliação, relatório, publicação |
| `fpas/` | Base comum: coleta de dados, contrato dos satélites, avaliação e relatório padrão |
| `satelites/` | Um pacote por satélite: `ficha.toml`, modelo, `rodar.py`, `ponte.py` e `saida/` |
| `blocos/` | Blocos a jusante da projeção |
| `analises/` | Testes do modelo contra os dados |
| `vintages/` | Uma pasta por vintage: `base.csv`, `estado.json`, `hash.txt` |
| `rodadas/` | Arquivos das rodadas e os resultados congelados, relatórios e Focus |
| `site/` | Painel (HTML, CSS e JS); `site/data` e `site/docs` são gerados no deploy |
| `docs/` | Esta documentação (MkDocs) |
| `dados/cache/` | Última cópia de cada série, usada quando a fonte sai do ar |

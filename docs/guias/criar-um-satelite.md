# Criar um satélite

Um satélite é um modelo que roda à parte e só sugere tunes ([ADR 0015](../adr/0015-satelites-so-sugerem.md)). O roteiro abaixo segue os três satélites existentes.

## 1. Estrutura

```text
satelites/<nome>/
  __init__.py        # docstring do pacote
  rodar.py           # roda o modelo e grava saida/
  <nome>_modelo.py   # o modelo (se for grande)
  saida/ultima.json  # última edição (o painel lê esta)
```

## 2. Saída

`rodar.py` grava `saida/ultima.json` e uma cópia datada, só quando a informação muda (use `--forcar` para gravar mesmo assim). Campos que a interface usa:

| Campo | Conteúdo |
|---|---|
| `nome` | rótulo curto, usado nos motivos e nos grupos de sugestão |
| `gerado_em` | data e hora ISO |
| `sugestoes` | lista de `{var, trimestre, valor, fonte, meses}`; `var` precisa estar em `TUNAVEIS` e `valor` na unidade exibida |
| `avaliacao` | `{aprovado: bool, criterio: str}`; para premissas sem teste, `criterio` começa com "premissa" |

O quadro detalhado na aba *Satélites* hoje é específico de cada satélite (`site/app.js`). A Fase 0 do [roadmap](../roadmap.md) troca isso pelo contrato de satélite ([ADR 0021](../adr/0021-satelites-como-produtos-independentes.md), proposto): ficha, três modos de uso (independente, ponte para o QPM e condicionado à casa) e camada comum de dados, avaliação e relatório. Este guia será refeito quando a Fase 0 for implementada.

## 3. Avaliação

Todo satélite de previsão precisa de avaliação pseudo-fora da amostra contra referências simples (sazonal ingênuo, AR(1), Focus). O critério de aprovação fica explícito em `avaliacao.criterio`.

## 4. Workflow

Copie um dos `satelite-*.yml`: agenda nos dias úteis, `concurrency: commits`, commit só quando `saida/` mudar. Inclua o nome do workflow no `workflow_run` de `pages.yml`, para o painel republicar.

## 5. Coleta

Use a coleta do QPM (`qpm.dados.sgs`, `qpm.dados.fred`), que tenta de novo e guarda cópia local. Só dados públicos.

## 6. Documente

Docstrings NumPy (com unidades e frequência), uma seção em `docs/referencia/api/satelites.md`, a tabela "Onde estamos" do `ROADMAP.md`, o README e o CHANGELOG. Se o satélite replica uma skill, registre no `CLAUDE.md`.

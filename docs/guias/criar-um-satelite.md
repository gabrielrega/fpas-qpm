# Criar um satélite

Um satélite é um modelo próprio que funciona sozinho, com relatório próprio, e pode alimentar o QPM com sugestões de tune ([ADR 0021](../adr/0021-satelites-como-produtos-independentes.md)). Nada entra sozinho na base ([ADR 0015](../adr/0015-satelites-so-sugerem.md)). O roteiro abaixo segue os satélites de IPCA, PIB e EUA.

## 1. Estrutura

```text
satelites/<chave>/
  __init__.py      # docstring do pacote
  ficha.toml       # o que o satélite é (lida pelo painel e pela documentação)
  modelo.py        # as contas (ou a pipeline espelhada da skill)
  rodar.py         # linha de comando padrão: monta e grava a edição
  ponte.py         # opcional: edição -> sugestões de tune do QPM
  saida/           # edições gravadas (e saida/condicionado/, se houver)
```

## 2. Ficha

```toml
chave = "copom"                       # igual ao nome da pasta
nome = "Copom"
tema = "Juros, crédito e Copom"      # sub-aba no painel; um dos fpas.satelite.TEMAS
pergunta = "O que o Copom faz nas próximas reuniões?"
frequencia = "a cada reunião e a cada Focus"
horizonte = "próximas 4 reuniões"
agenda = "dias úteis, 10h47"
skill = ""                            # skill espelhada, se houver
modos = ["independente", "condicionado"]
criterio = "Brier score menor que o da regra ingênua (repetir a última decisão)"
metodo = """Texto do método, em prosa."""

[ponte]                               # opcional
variaveis = ["RS"]                    # variáveis tunáveis do QPM
descricao = "Selic média do trimestre"

[condicionado]                        # obrigatório se houver o modo
usa = ["D4L_CPI", "L_GDP_GAP"]        # variáveis da casa usadas
descricao = "inflação e hiato da projeção da casa"

[fontes]
"BCB SGS" = "meta Selic (432)"
```

Os testes conferem os campos obrigatórios, que as variáveis da ponte são tunáveis e que, no modo condicionado, o satélite não sugere tune numa variável que recebeu da casa.

## 3. Modos

- **Independente:** só dados públicos. É o produto do satélite: relatório e página próprios.
- **Condicionado:** refeito com premissas da projeção da casa vigente (`fpas.satelite.casa_vigente`). Grava em `saida/condicionado/`. A chave da edição inclui o nome da rodada, para que uma casa nova gere edição nova.

A ponte para o QPM vale nos dois modos.

## 4. Linha de comando e edição

```python
from fpas import avaliacao as fav, dados as fdados, satelite as fs

ficha = fs.ler_ficha(PASTA_SAT)
a = fs.argumentos(ficha["nome"], ficha).parse_args(argv)   # --modo --casa --saida --forcar
...
ed = fs.edicao(ficha, identificador, a.modo, chave,
               resumo=[...], tabelas=[fs.tabela(...)], graficos=[fs.grafico(...)],
               avaliacao=fav.resumo(...), sugestoes=ponte.sugestoes(...),
               informacao=fdados.informacao({...}), fontes={...})
fs.gravar(PASTA_SAT, ed, a.forcar, a.saida)
```

`gravar` só grava se a `chave` mudou. Com `--forcar`, usado quando o código muda, compara o resultado e só grava se ele mudou ([ADR 0075](../adr/0075-edicao-so-com-resultado-novo.md)). Também mantém o histórico em `edicoes.json` e gera o relatório (Markdown, HTML imprimível, PNG dos gráficos e um CSV por tabela). Com `--saida DIR`, grava uma edição avulsa numa pasta, sem tocar no histórico: é o uso independente fora do FPAS.

O painel monta a página do satélite a partir da ficha e da edição, sem código específico. O `tema` precisa ser um dos `fpas.satelite.TEMAS` (o teste das fichas confere). Com variáveis na `[ponte]`, o satélite aparece entre os que sugerem tunes; sem elas, entre os que monitoram ou alimentam contas derivadas. O endereço `#sat-<chave>` abre a página dele.

Um satélite que oferece mais de uma trajetória passa `opcao` em `fs.sugestao` (por exemplo, `opcao="BEER"`): o painel mostra, na grade de tunes, uma linha por satélite e opção, e o analista aplica a opção inteira com **Aplicar todas** ([ADR 0048](../adr/0048-opcoes-de-projecao-do-cambio.md)).

## 5. Dados

Use a coleta comum (`fpas.dados`): `serie_sgs`, `serie_fred`, `serie_ipeadata`, `tabela_sidra`, `olinda`, `sgs_janelas` (séries diárias longas). Ela tenta de novo, guarda cópia local e devolve a fonte efetiva. Registre o conjunto de informação com `fdados.informacao`. Só dados públicos.

## 6. Avaliação

Todo satélite de previsão tem avaliação pseudo-fora da amostra contra referências simples (sazonal ingênuo, AR, passeio aleatório, regra ingênua, Focus quando houver), com `fav.metricas` e `fav.diebold_mariano`, e publica o resultado com `fav.resumo`. Premissas de fontes oficiais usam o status `"premissa"`.

Depois que a casa usa uma sugestão e sai o dado, a avaliação ex post compara o erro da sugestão com o da base do modelo nos mesmos trimestres (`qpm.avaliar.uso_satelites`) e mostra o resultado na página do satélite.

## 7. Workflow

Copie um dos `satelite-*.yml`: agenda nos dias úteis, `concurrency: commits-${{ github.workflow }}`, checkout com `ref: ${{ github.ref_name }}` (a ponta do branch), commit só quando `saida/` mudar. Se houver modo condicionado, rode os dois modos e acrescente o gatilho `workflow_run` do *Congelar projeção da casa*. Inclua o nome do workflow no `workflow_run` de `pages.yml`.

## 8. Documente

Docstrings NumPy (com unidades e frequência), uma seção em `docs/referencia/api/satelites.md`, ADR da especificação, `ROADMAP.md`, README e CHANGELOG. Se o satélite replica uma skill, registre no `CLAUDE.md`.

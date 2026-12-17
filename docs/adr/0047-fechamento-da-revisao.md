# ADR 0047 — Fechamento da revisão geral de 16/12/2026

- **Status:** Aceita (implementada na 1.19.0)
- **Data da decisão:** 2026-12-16
- **Origem:** revisão geral de 16/12/2026; ADRs [0043](0043-borda-irregular.md) a [0046](0046-estimacao-conjunta.md)

## Contexto

A revisão de 16/12/2026 olhou o modelo, o código, a automação e a documentação depois de 14 versões em poucos dias. Os itens de modelo viraram os ADRs 0043 (borda irregular), 0044 (cunha do Focus), 0045 (âncora do BC) e 0046 (estimação conjunta). Faltavam:

- **ADRs pendentes:** 19 ADRs marcados como "registro retroativo, a revisar". ADR aceito não se edita: o veredito de cada um fica neste ADR.
- **Ordem da automação:** satélite e rodada se encadeavam pelo horário do cron. O cron do GitHub atrasa; o satélite de curva das 18h07 nem sempre terminava antes da rodada das 18h17, e os de trabalho e de contas externas rodavam depois da rodada da manhã.
- **Vintages sem motivo:** não dava para saber se uma vintage era de dado novo ou de código novo, o que importa na avaliação ex post.
- **Rótulos fixos nas análises:** `teste_inflacao` e `teste_curva_is` escreviam valores de calibração antigos no rótulo da variante em uso.

## Decisão

- **Rodada depois dos satélites que ela lê.** O workflow da rodada passa a disparar também quando terminam com sucesso os satélites de trabalho, de curva e de contas externas (`workflow_run`), além dos horários de sempre.
- **Satélites na assinatura.** As últimas edições desses satélites (`qpm.rodada.SATELITES_DA_RODADA`) entram na assinatura: uma edição nova grava vintage, mesmo sem dado novo.
- **Motivo da vintage.** A vintage grava a assinatura por componente (`assinaturas.json`: `dados`, `satelites`, `codigo`) e, no estado, o `motivo`: o que mudou desde a anterior.
- **Rótulos das análises** lidos da calibração em uso.
- **Vereditos dos ADRs "a revisar":**

| ADR | Veredito |
|---|---|
| [0001](0001-qpm-canonico-calibrado.md) QPM canônico, calibrado, Python, dados públicos | Confirmado, com uma mudança: o núcleo agora é estimado ([0046](0046-estimacao-conjunta.md)); Taylor e estados estacionários seguem calibrados. Dados públicos, com a exceção do Yahoo ([0027](0027-satelite-cambio.md)). |
| [0002](0002-nuvem-actions-pages-motor-duplicado.md) Nuvem sem servidor, motor duplicado em JS | Confirmado; ordem entre satélites e rodada por `workflow_run` (este ADR). |
| [0003](0003-vintages-imutaveis.md) Vintages imutáveis, gravadas quando dados ou modelo mudam | Confirmado e ampliado: borda irregular ([0043](0043-borda-irregular.md)), satélites lidos pela rodada e motivo gravado (este ADR). |
| [0004](0004-taxas-em-capitalizacao-continua.md) Taxas contínuas no modelo | Confirmado. |
| [0005](0005-juro-real-ex-ante-12-meses.md) Juro real ex ante pela expectativa do modelo | Confirmado. Usar a expectativa de mercado (opção B do [0044](0044-cunha-do-focus-persistente.md)) fica em aberto. |
| [0006](0006-meta-percebida.md) Meta percebida no lugar da do CMN | Substituído em parte pelo [0045](0045-ancora-do-bc.md): o BC persegue metade de cada uma; a meta percebida segue observada. |
| [0007](0007-sem-curto-prazo-automatico.md) Curto prazo sem Focus nem realizado automático | Confirmado. A borda ([0043](0043-borda-irregular.md)) não é curto prazo: são observáveis do filtro; IPCA mensal e PIB do trimestre em curso continuam com os satélites. |
| [0008](0008-inflacao-em-dois-blocos.md) Inflação em dois blocos | Estrutura confirmada; valores pelo [0046](0046-estimacao-conjunta.md) (ρn 0,19; a4 0,04: o choque de oferta quase não contamina o núcleo). |
| [0009](0009-inercia-em-12-meses.md) Inércia pela inflação de 12 meses | Confirmado; a1 = 0,80 pelo [0046](0046-estimacao-conjunta.md). |
| [0010](0010-cambio-real-fora-da-is.md) Câmbio real fora da IS; IS recalibrada | Estrutura confirmada (`b4` = 1 fixo); valores substituídos pelo [0046](0046-estimacao-conjunta.md). |
| [0011](0011-potencial-flexivel.md) Potencial mais flexível | Confirmado; ρg = 0,94 pelo [0046](0046-estimacao-conjunta.md). |
| [0012](0012-filtro-univariado.md) Filtro univariado | Confirmado por ora; o filtro multivariado segue no roadmap. |
| [0013](0013-ancoras-pelo-teste-fora-da-amostra.md) Âncoras pelo teste fora da amostra | Substituído pelo [0046](0046-estimacao-conjunta.md) nos valores e no método (estimação conjunta e janela reservada, em vez de um parâmetro por vez na mesma janela). O juro neutro (`prem_ss` = 5,75) foi retestado no [0045](0045-ancora-do-bc.md) e ficou. |
| [0014](0014-tunes-exatos-nao-antecipados.md) Tunes exatos, não antecipados | Tunes exatos confirmados; os antecipados vieram com o [0031](0031-tunes-antecipados.md). |
| [0015](0015-satelites-so-sugerem.md) Satélites só sugerem e replicam as skills | "Só sugerem" confirmado; a replicação ficou só no IPCA ([0028](0028-pib-segunda-variante-sem-skill.md)). |
| [0016](0016-premissas-externas-so-eua.md) Premissas externas só dos EUA | Confirmado; commodities entram por satélite ([0041](0041-satelite-de-commodities-e-igps.md)). |
| [0017](0017-avaliacao-ex-post-em-tres-parcelas.md) Avaliação ex post em três parcelas | Confirmado; refaz a conta com a borda da vintage ([0043](0043-borda-irregular.md)) e agora pode separar vintages de dado e de código (`motivo`). |
| [0018](0018-cambio-real-bilateral-e-nominal-por-identidade.md) Câmbio real bilateral; nominal por identidade | Confirmado; o nominal passou a ser observado no filtro a partir do último trimestre com câmbio real ([0043](0043-borda-irregular.md)). |
| [0019](0019-nucleo-com-pesos-fixos.md) Núcleo com pesos fixos e dessazonalização própria | Confirmado. Os fatores sazonais usam a amostra inteira, o que vaza um pouco de informação para o histórico; fica anotado. |

## Pontos que ficam em aberto

- **Primário de equilíbrio.** `prim_ss` = 3,6% do PIB, o que estabiliza a dívida com o juro neutro do modelo. A base embute um ajuste fiscal que nem o satélite fiscal nem o mercado projetam. Até uma decisão, o caminho é aplicar como tunes de `PRIM_T` as sugestões do satélite fiscal.
- **Viés da Selic para baixo.** Todos os modelos erraram a Selic de 2023–2026 para baixo (−2,7 a −3,5 p.p. em 8 trimestres): é tema de juro neutro e prêmio.
- **Opção B da cunha:** expectativa de mercado no juro real ou na credibilidade ([0044](0044-cunha-do-focus-persistente.md)).
- **Repositório público:** a projeção da casa (`rodadas/`) e os dados do Yahoo ficam abertos. Decisão de negócio.
- **Janela reservada usada:** a de 2023–2026 já foi usada uma vez ([0046](0046-estimacao-conjunta.md)); a próxima revisão deve andar para frente.

## Alternativas

- **Um só workflow com todos os satélites e a rodada em sequência:** a ordem fica garantida, mas uma falha de um satélite derruba tudo, e cada satélite perde o próprio horário (as divulgações saem em horas diferentes). O `workflow_run` encadeia só o que a rodada lê.
- **Deixar os satélites fora da assinatura:** a vintage só mudava com dado novo, e o painel mostrava blocos a jusante de uma edição anterior.
- **Editar os ADRs antigos:** contraria a regra de que ADR aceito não se edita.

## Consequências

- Mais vintages: uma por edição nova dos três satélites, além das de dado novo (já diárias com a borda). Cada uma diz por que foi gravada.
- A avaliação ex post pode filtrar vintages de código (`motivo` contém `codigo`).
- A revisão de 16/12/2026 termina aqui; os pontos em aberto acima entram no roadmap.

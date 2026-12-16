# ADR 0043 — Borda irregular: o trimestre em curso entra no filtro

- **Status:** Proposta · em laboratório (`lab/borda-irregular`)
- **Data da decisão:** 2026-12-16
- **Origem:** revisão geral de 16/12/2026 (item 1); `analises/teste_borda.py`; complementa o [ADR 0007](0007-sem-curto-prazo-automatico.md)

## Contexto

O filtro parava no último trimestre com PIB divulgado. Tudo o que saía depois ficava de fora da base do modelo, mesmo as séries que já são observáveis do filtro: Selic, câmbio e as expectativas do Focus. Entre a divulgação do PIB de um trimestre e a do seguinte passam três meses, e a base podia ficar até seis meses atrasada em juros, câmbio e expectativas.

O caso que motivou a revisão: no 4º trimestre de 2026, o Focus 12 meses subiu de 4,4% para 5,5% e a meta percebida (Focus de 3 anos à frente) de 3,5% para 4,0%. A vintage de 16/12 ainda partia de 2026T3. A base projetava IPCA de 3,8% em 2027 (Focus: 5,3%) e câmbio de R$ 5,18 no 4º trimestre, contra a PTAX média de R$ 5,40 em outubro e novembro. O painel mostrava esses meses no cartão "trimestre corrente", mas eles não mudavam a base.

O [ADR 0007](0007-sem-curto-prazo-automatico.md) proíbe preencher o curto prazo da projeção com o Focus ou com dados realizados: o curto prazo da inflação e da atividade é dos satélites. Os dados que entram aqui são outra coisa: observáveis que o filtro já usa no histórico, só que de um trimestre que ainda não terminou.

## Decisão

- **Borda irregular no filtro.** Os trimestres depois do último com PIB entram no filtro de Kalman com o que já saiu deles (`qpm.dados.borda`):
  - toda observável com o trimestre fechado entra como no histórico (IPCA cheio e núcleo, câmbio real, fiscal, spread, EUA): é o que acontece em janeiro e fevereiro, com o 4º trimestre fechado e o PIB ainda por sair;
  - com o trimestre incompleto, entram só Selic, câmbio nominal (PTAX), Focus 12 meses e meta percebida, pela média do que já saiu (`qpm.dados.OBS_PARCIAIS`);
  - o PIB e os meses avulsos do IPCA não entram: o curto prazo da inflação e da atividade continua com os satélites e os tunes ([ADR 0007](0007-sem-curto-prazo-automatico.md) vale como estava).
- **Câmbio nominal observado.** ``L_S`` (100·log da PTAX) passa a ser observável do filtro a partir do último trimestre com câmbio real observado. Antes ficava fora do filtro e era trocado pela PTAX depois. Sem borda, o resultado é o mesmo (diferença máxima de 0,002 nos últimos 10 anos de estado suavizado).
- **A base passa pelos dados da borda.** Os trimestres da borda continuam sendo os primeiros da projeção, tunáveis. A base neles é ``x(p) = c + P·x(p−1) + Q·e(p)``, com ``e(p)`` os choques que o filtro atribui a eles (`qpm.rodada.filtrar`). Os tunes se somam por cima: um tune de Selic no trimestre em curso substitui a Selic observada.
- **Incerteza e decomposição.** Nos trimestres da borda, o leque usa a covariância suavizada do filtro; depois, a recursão de sempre. Os choques da borda entram nas contribuições da decomposição, não na parte dos tunes.
- **Registro.** A vintage grava a borda (`borda` no `estado.json`, com os meses usados de cada série, e `borda.csv`), os choques e as covariâncias (`solucao.borda` e `solucao.cov_borda`). A assinatura passa a incluir a borda. O congelamento e a avaliação ex post refazem a conta com a borda da vintage da rodada.

## Resultado

Pseudo-OOS com dados finais (`analises/teste_borda.py`, origens 2012T4–2024T4, alvos sem 2020T1–2021T2). As parciais entram com a média do trimestre inteiro, então o ganho é um teto. "Dezembro": só as parciais do trimestre seguinte, entre a divulgação do PIB e o fim do trimestre. "Típica": o trimestre seguinte fechado e o outro com as parciais, a situação na maior parte do ano.

| RMSE, p.p. | h = 1 | h = 2 | h = 4 | h = 8 |
|---|---|---|---|---|
| IPCA 4 tri, sem borda | 0,89 | 1,57 | 2,68 | 3,44 |
| IPCA 4 tri, borda de dezembro | 0,80 | 1,38 | 2,58 | 3,17 |
| IPCA 4 tri, borda típica | 0,00 | 0,80 | 1,93 | 3,16 |
| IPCA 4 tri, AR(1) com o trimestre seguinte fechado | 0,00 | 0,89 | 1,97 | 2,71 |
| Selic, sem borda | 0,60 | 1,23 | 2,28 | 3,77 |
| Selic, borda de dezembro | 0,00 | 0,66 | 2,00 | 3,68 |
| Selic, borda típica | 0,00 | 0,00 | 1,35 | 3,37 |
| PIB 4 tri, sem borda | 1,14 | 1,98 | 3,27 | 3,04 |
| PIB 4 tri, borda de dezembro | 1,12 | 1,94 | 3,26 | 2,92 |
| PIB 4 tri, borda típica | 0,94 | 1,69 | 3,00 | 2,88 |

A borda melhora as três variáveis em todos os horizontes. Não resolve a fraqueza do modelo na inflação: com a mesma informação, a borda típica empata com o AR(1) em 4 trimestres e perde em 8. Com a borda de dezembro, o viés do IPCA em 4 trimestres vai de −0,30 para −0,54 p.p.

Na vintage de 16/12/2026, com 2026T4 na borda (Selic de out–dez, PTAX de out–nov, Focus até 11/12): IPCA de 2027 na base de 3,8% para 4,4%, Selic no fim de 2027 de 12,2% para 12,6% e câmbio do 4º trimestre de R$ 5,18 para R$ 5,40.

## Alternativas

- **Ficar como estava** e deixar o trimestre corrente para os tunes: a base fica até seis meses atrasada justamente nas variáveis com dado diário, e cada analista refaz à mão o que o filtro faz de forma coerente.
- **Tunes automáticos com os dados parciais:** o tune escolhe um único choque por variável; o filtro distribui a informação entre todos os choques pelas variâncias estimadas. Também contrariaria o [ADR 0015](0015-satelites-so-sugerem.md) (nada entra sozinho como tune).
- **Também os meses avulsos do IPCA e da atividade:** é o trabalho dos satélites (nowcast do PIB, IPCA bottom-up), com modelos próprios para o trimestre incompleto. Colocar meses avulsos no filtro trimestral misturaria as duas coisas e contrariaria o [ADR 0007](0007-sem-curto-prazo-automatico.md).
- **Só meses fechados:** menos vintages (o mês em curso muda a cada dia), mas atrasa em até um mês justamente o tipo de informação que motivou a mudança.
- **Erro de medida maior para as médias parciais:** seria o mais correto (dois meses de PTAX não são o trimestre). Fica para depois, se a avaliação ex post mostrar que a borda erra mais que o esperado.
- **Mover os trimestres da borda para o histórico:** impediria tunes neles (o IPCA do satélite para o trimestre em curso, por exemplo).

## Consequências

- A base reage a juros, câmbio e expectativas no mesmo dia em que saem; a rodada automática grava uma vintage nova a cada dia útil com dado novo (antes, só quando mudava um trimestre fechado). Cerca de 300 KB por vintage.
- O cartão "trimestre corrente" do painel continua mostrando os meses; Selic e câmbio deles agora já estão na base.
- A conta muda em `qpm/motor.py` (`projetar`, `kalman`), `qpm/rodada.py` (`filtrar`), `qpm/leque.py`, `qpm/decomposicao.py`, `qpm/congelar.py`, `qpm/avaliar.py` e `site/motor.js`, com paridade testada (`tests/test_borda.py`).
- Vintages antigas, sem borda, continuam funcionando: sem `solucao.borda`, a conta é a de antes.
- A cunha do Focus 12 meses continua sem persistência: o Focus observado na borda ainda volta de uma vez para a expectativa do modelo no trimestre seguinte. É o item 5 da revisão.

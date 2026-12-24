# Sua primeira projeção da casa

Neste tutorial você vai abrir o painel, ler a base do modelo, aplicar a sugestão de um satélite, fixar a Selic de um trimestre, ver o efeito no resto da projeção e enviar a rodada para congelar. No fim, terá uma projeção da casa registrada com o seu nome.

Você vai precisar de um navegador e, para o último passo, de acesso de escrita ao repositório `gabrielrega/fpas-qpm` no GitHub.

## 1. Abra o painel

Abra [o painel](https://gabrielrega.github.io/fpas-qpm/). No alto, as pílulas mostram a vintage em uso, o último trimestre com dados e a projeção da casa vigente.

A aba **Projeção da casa** abre com a rodada vigente para o ano escolhido: IPCA, PIB, Selic e câmbio. No alto, escolha comparar **Com a base de hoje** ou **Com o Focus**. Se a base com dados novos tiver se afastado da casa, um aviso oferece a comparação.

Role até **Trajetórias**. A área sombreada é a projeção; com a comparação ligada, a linha tracejada azul é a base do modelo, sem julgamento. A aba **Modelo base** mostra só essa base, com hiatos, tendências e equilíbrios.

## 2. Vá para a montagem

Clique na aba **Montar a projeção**. A **grade de tunes** tem uma linha por variável que você pode fixar e uma coluna por trimestre da projeção. Sem tunes, os valores da grade são a base do modelo.

Na barra de cima aparecem o número de tunes, se o rascunho está salvo neste navegador e a projeção de cada ano, com a diferença contra a base.

## 3. Aplique uma sugestão do satélite de IPCA

Na grade, na linha do **IPCA** (tri anualizado), clique em **sugestões**. Abre-se uma linha por fonte, com o valor sugerido em cada trimestre e a banda de 90% embaixo. Clique no valor do primeiro trimestre para aplicá-lo. **Aplicar** usa a linha inteira; **Grupo** aplica também as outras variáveis que o satélite sugere. Clicar de novo retira.

Observe três coisas:

- a célula correspondente da grade fica laranja: é um tune;
- as células dos trimestres seguintes ficam sombreadas: o tune mudou o resto da projeção;
- em **Tunes ativos**, a linha nova mostra o choque que o modelo precisou usar, em desvios-padrão, e o motivo já preenchido com a fonte.

## 4. Fixe a Selic de um trimestre

Na grade, clique na célula da **Selic** do segundo trimestre da projeção, digite um valor (por exemplo, `13,5`) e tecle **Enter**.

Veja o efeito nos gráficos de **Sua versão**: a linha verde sai da base no trimestre do tune, e o câmbio, o hiato e a inflação reagem pelos canais do modelo. Na tabela anual, as diferenças contra a base aparecem embaixo de cada número.

Se errar, use **Desfazer** (ou Ctrl+Z). Um valor que exija mais de 6 desvios-padrão, como uma Selic de 150, gera um aviso na hora.

Em **De onde vem a sua versão**, veja quanto cada satélite mudou o IPCA e a Selic, retire um deles com um clique e confira quais você não usou.

## 5. Escreva os motivos

Em **Tunes ativos**, preencha o motivo do tune da Selic (por exemplo, "comunicação do Copom"). Motivos vazios ficam marcados em amarelo.

Se algum choque passar de 2 desvios-padrão, ele aparece em vermelho: o modelo acha o tune pouco provável. Vale explicar por que na nota.

## 6. Feche a rodada

Desça até **Fechar a rodada**. O nome da rodada já vem sugerido (o mês e, se houver outra, um número). Preencha o seu nome e a nota: a história da projeção e os riscos. A lista de conferência mostra o que falta e, no fim do ano, quanto o seu IPCA exige dos meses que ainda não saíram.

Clique em **Enviar para congelar no GitHub**. O GitHub abre com o arquivo da rodada pronto em `rodadas/`. Confirme o commit no `main`.

## 7. Veja a projeção da casa

O Actions refaz a conta em Python sobre a vintage de base, grava o resultado e o relatório e publica o painel de novo. Em alguns minutos, a **Projeção da casa** passa a abrir com ela, e a aba **Rodadas** mostra tudo o que ela projeta, com o relatório imprimível e o CSV.

## O que você fez

Você partiu da base do modelo, aplicou um modelo satélite, impôs um julgamento sobre a Selic com o custo em desvios-padrão à vista e registrou tudo com autor, motivos e nota. Quando sair o dado dos trimestres projetados, a avaliação ex post vai separar o erro do seu julgamento, da revisão dos dados e do modelo.

Próximos passos: [congelar pela linha de comando](../guias/congelar-uma-rodada.md) e entender [como os tunes funcionam](../explicacao/julgamento-e-avaliacao.md).

# Julgamento e avaliação

O modelo dá uma base; a casa decide a projeção. Esta página explica como o julgamento entra, como medir o quanto ele pesa e como o FPAS confere, depois, se ele ajudou.

## Tunes: julgamento pelo choque

Um tune fixa uma variável num trimestre: "Selic de 13,75% no 1º tri de 2027". O modelo escolhe o choque da equação daquela variável (política monetária, no exemplo) que leva até lá e refaz todo o resto da projeção a partir disso. A lista de qual choque cada variável usa está na [nota técnica](nota-tecnica.md#projecao-e-tunes).

Três consequências práticas:

- **Coerência.** Um tune na Selic muda o câmbio, o hiato e a inflação pelos canais do modelo. Não há número solto.
- **Custo visível.** O choque exigido, em desvios-padrão, aparece ao lado de cada tune. Acima de 2 desvios, o tune é pouco provável para o modelo: ou o analista sabe algo que o modelo não sabe (e escreve no motivo), ou vale rever o tune.
- **Um choque por trimestre e equação.** IPCA 12 meses, IPCA trimestral e não-núcleo usam o mesmo choque de oferta: só um deles pode ser fixado por trimestre. A interface troca o anterior e avisa.

Por padrão, os tunes são surpresas: uma trajetória de Selic imposta para quatro trimestres entra como quatro surpresas ([ADR 0014](../adr/0014-tunes-exatos-nao-antecipados.md)). Quando os agentes já conhecem o choque (uma trajetória anunciada, um reajuste contratado), marque o tune como **antecipado**: as expectativas reagem desde o início da projeção, e a inflação esperada, o juro real e o câmbio se movem antes do trimestre do tune ([ADR 0031](../adr/0031-tunes-antecipados.md)).

## Satélites: julgamento com modelo

O curto prazo (IPCA dos próximos meses, PIB do trimestre corrente, premissas externas) costuma ser o tune mais importante e o mais tentador de preencher com o mercado. O FPAS não faz isso ([ADR 0007](../adr/0007-sem-curto-prazo-automatico.md)): o curto prazo vem de modelos próprios, os satélites, que publicam sugestões com a avaliação fora da amostra ao lado. O analista aplica o que fizer sentido, e o motivo do tune registra a fonte.

## Avaliação ex post

Quando sai o dado de um trimestre projetado, o erro da casa (realizado − casa) se decompõe em três parcelas que somam o erro ([ADR 0017](../adr/0017-avaliacao-ex-post-em-tres-parcelas.md)):

| Parcela | Conta | Pergunta |
|---|---|---|
| Julgamento | base do modelo − casa | Os tunes ajudaram ou atrapalharam? |
| Revisão de dados | base refeita com o histórico revisto − base original | Quanto do erro veio de o histórico ter mudado? |
| Modelo e choques | realizado − base com dados revistos | O que o modelo, com os dados certos, não previu? |

A base com dados revistos usa a solução e os choques da vintage da rodada, sobre o histórico mais recente cortado no último trimestre da rodada. Assim, só os dados mudam. A avaliação não é gravada: é recalculada a cada vintage, no deploy do painel, e aparece no detalhe de cada rodada.

Desde a 1.3.0, as rodadas guardam o leque de incerteza ([ADR 0023](../adr/0023-leque-de-incerteza.md)), e a avaliação conta quantos realizados caíram dentro das faixas de 70% e 90%. Com faixas bem calibradas, as frações tendem a 70% e 90%; frações bem menores pedem variâncias de choque maiores, e bem maiores, menores.

## A história da projeção

A decomposição por choques ([ADR 0024](../adr/0024-decomposicao-por-choques.md)) mostra, no painel e no relatório, de onde vem cada trajetória: no histórico, os choques que o filtro estimou; na projeção, a propagação deles mais os choques dos tunes. O modo *casa − base* isola o julgamento: as barras mostram quanto cada grupo de tunes afastou a variável da base do modelo. É a pergunta "a Selic está alta por causa de quê?" respondida pelo próprio modelo.

# ADR 0028 — Nowcast do PIB: IMFNow como comparação, horizonte t+1 e fim do espelhamento com a skill

- **Status:** Aceita (implementada na 1.5.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (satélites); decisão do responsável pelo projeto

## Contexto

O satélite de PIB era uma cópia da pipeline da skill `nowcast-pib-trimestral`, e mudanças de especificação valiam para os dois lados. O roadmap previa uma segunda variante com o IMFNow (FMI, WP/26/240) e o horizonte t+1. O responsável decidiu que a variante não muda a skill e que o satélite não precisa mais segui-la.

## Decisão

- **O satélite de PIB deixa de espelhar a skill**: evolui no FPAS, e a ficha não aponta mais para ela. O de IPCA continua espelhando a `ipca-mensal`.
- **IMFNow como comparação:** o satélite lê a última rodada publicada no repositório público `gabrielrega/imfnow-teste` (nowcast e pseudo-fora da amostra por meses de informação, com os mesmos indicadores das bridges), com cópia local. O IMFNow aparece no nowcast e na avaliação (nos trimestres em comum, contra o AR(1)), mas não é escolhido sozinho como preferido, porque os hiperparâmetros dele são calibrados na amostra completa.
- **Horizonte t+1:** o trimestre seguinte ao alvo sai de um AR(1) do PIB alimentado pelo nowcast do modelo preferido, avaliado contra o AR(1) em dois passos; o satélite sugere também esse trimestre ao QPM, com banda de 90%.

## Alternativas

- **Rodar o IMFNow no próprio FPAS:** exige R e cerca de 40 minutos por calibração; fica no repositório próprio.
- **Modelo de fatores em Python** com um painel largo de indicadores mensais: fica para depois, com a revisão dos indicadores.

## Consequências

- Quando a rodada do IMFNow fica para trás (outro trimestre-alvo), o satélite avisa e mostra só a avaliação.
- O t+1 por AR(1) ainda erra quase o mesmo que o AR(1) em dois passos; a tabela avisa quando não bate a referência.

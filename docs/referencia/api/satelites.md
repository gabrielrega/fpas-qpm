# Satélites

Os satélites funcionam sozinhos e só sugerem tunes ao QPM ([ADR 0015](../../adr/0015-satelites-so-sugerem.md), [ADR 0021](../../adr/0021-satelites-como-produtos-independentes.md)). Cada um segue o contrato de `fpas.satelite`. Os de IPCA e PIB são cópias das pipelines das skills `ipca-mensal` e `nowcast-pib-trimestral`: mudança de especificação vale para os dois lados.

## IPCA bottom-up

::: satelites.ipca.rodar

::: satelites.ipca.ponte

::: satelites.ipca.ipca_modelo

## Nowcast do PIB

::: satelites.pib.rodar

::: satelites.pib.ponte

::: satelites.pib.pib_modelo

## Copom

::: satelites.copom.rodar

::: satelites.copom.ponte

::: satelites.copom.copom_modelo

## Premissas externas (EUA)

::: satelites.externo.rodar

::: satelites.externo.ponte

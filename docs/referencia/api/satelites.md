# Satélites

Os satélites funcionam sozinhos e só sugerem tunes ao QPM ([ADR 0015](../../adr/0015-satelites-so-sugerem.md), [ADR 0021](../../adr/0021-satelites-como-produtos-independentes.md)). Cada um segue o contrato de `fpas.satelite`. O de IPCA é cópia da pipeline da skill `ipca-mensal`: mudança de especificação vale para os dois lados. O de PIB nasceu da skill `nowcast-pib-trimestral`, mas evolui só no FPAS desde a 1.5.0 ([ADR 0028](../../adr/0028-pib-segunda-variante-sem-skill.md)).

## IPCA bottom-up

::: satelites.ipca.rodar

::: satelites.ipca.ponte

::: satelites.ipca.ipca_modelo

## Preços por grupo: base comum

::: satelites.precos_comum

## Alimentos

::: satelites.alimentos.rodar

::: satelites.alimentos.alimentos_modelo

## Administrados

::: satelites.administrados.rodar

::: satelites.administrados.administrados_modelo

## Serviços e salários

::: satelites.servicos.rodar

::: satelites.servicos.servicos_modelo

## Nowcast do PIB

::: satelites.pib.rodar

::: satelites.pib.ponte

::: satelites.pib.pib_modelo

::: satelites.pib.variante

::: satelites.pib.fatores

## Mercado de trabalho

::: satelites.trabalho.rodar

::: satelites.trabalho.trabalho_modelo

## Contas externas

::: satelites.contas_externas.rodar

::: satelites.contas_externas.ce_modelo

## Petróleo

::: satelites.petroleo.rodar

::: satelites.petroleo.petroleo_modelo

## Combustíveis no Brasil

::: satelites.combustiveis.rodar

::: satelites.combustiveis.combustiveis_modelo

## Eletricidade e hidrologia

::: satelites.eletricidade.rodar

::: satelites.eletricidade.eletricidade_modelo

## Conjunto de estimativas do hiato

::: satelites.hiato.rodar

::: satelites.hiato.hiato_modelo

## Risco de recessão

::: satelites.recessao.rodar

::: satelites.recessao.recessao_modelo

## Economia global além dos EUA

::: satelites.mundo.rodar

::: satelites.mundo.mundo_modelo

## Atividade de alta frequência

::: satelites.atividade.rodar

::: satelites.atividade.atividade_modelo

## Safra e PIB agro

::: satelites.safra.rodar

::: satelites.safra.safra_modelo

## Commodities e IGPs

::: satelites.igp.rodar

::: satelites.igp.igp_modelo

## Curva de juros

::: satelites.curva.rodar

::: satelites.curva.curva_modelo

## Crédito e condições financeiras

::: satelites.credito.rodar

::: satelites.credito.ponte

::: satelites.credito.credito_modelo

## Fiscal

::: satelites.fiscal.rodar

::: satelites.fiscal.ponte

::: satelites.fiscal.fiscal_modelo

## Copom

::: satelites.copom.rodar

::: satelites.copom.ponte

::: satelites.copom.copom_modelo

## Câmbio: global × doméstico

::: satelites.cambio.rodar

::: satelites.cambio.ponte

::: satelites.cambio.projecao

::: satelites.cambio.condicionado

::: satelites.cambio.cambio_modelo

## Premissas externas (EUA)

::: satelites.externo.rodar

::: satelites.externo.ponte

# ADR 0058 — Energia a jusante

- **Status:** Aceita (implementada na 1.25.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 6 do roadmap (bloco a jusante "Energia")

## Contexto

Os clientes de energia querem a demanda de combustíveis e de eletricidade coerente com o PIB da casa, além dos preços de energia.

## Decisão

- **Demanda** (`blocos/energia.py`): o crescimento anual das vendas de diesel e do ciclo Otto (ANP) e da carga de energia do SIN (ONS) é regredido no crescimento do PIB, de 2004 em diante, sem 2020–21. A projeção usa o PIB da tabela anual da projeção, a partir do último ano completo de cada série. As séries vêm da cópia local do satélite de atividade.
- **Preços:** gasolina, diesel e gás de botijão no IPCA, de dezembro a dezembro, da última edição do satélite de combustíveis, nos anos que ela cobre.
- **Saída:** `energia` nos blocos a jusante da vintage e da casa, no relatório, no painel e na tabela do cliente de energia (`blocos/cenarios.toml`).

## Alternativas consideradas

- **Elasticidades ao consumo e ao preço real:** os preços projetados só cobrem o ano seguinte, e o consumo das famílias a jusante não soma o PIB. O PIB é o insumo mais firme.
- **Modelo de demanda de energia elétrica por classe (residencial, industrial, comercial):** pede as séries da EPE por classe, que ficam para quando houver cliente para isso.

## Consequências

- **Elasticidades ao PIB:** 1,22 no diesel (constante de −0,2 p.p.), 0,84 no ciclo Otto (+2,9 p.p.) e 0,54 na carga (+1,6 p.p.). Com o PIB da casa de 17/12/2026, a demanda de diesel cresce 1,9% em 2026 e 1,3% em 2027.
- **Dependência da cópia local:** o bloco depende da cópia local de outro satélite. Sem ela (repositório novo, sem a primeira edição do satélite de atividade), o bloco fica de fora com um aviso.

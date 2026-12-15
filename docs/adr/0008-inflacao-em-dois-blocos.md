# ADR 0008 — Inflação em dois blocos: núcleo com Phillips e choque de oferta que se dissipa

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.4.0

## Contexto

Com o curto prazo do IPCA puxando a projeção, um choque pesado de começo de ano entrava pela curva de Phillips como inércia: o modelo levava o IPCA de 2027 a 6,6%, o BC do modelo subia juros e o PIB caía. Choques de custos, tarifas ou clima deveriam se dissipar sozinhos e não ser combatidos com juros.

## Decisão

Separar o IPCA em núcleo (bens industriais e serviços) e não-núcleo (alimentação no domicílio e administrados). O núcleo segue uma curva de Phillips; o não-núcleo é um choque de oferta que volta ao ritmo do núcleo, com repasse parcial ao núcleo. A regra de Taylor olha o núcleo. O filtro observa o IPCA cheio e o núcleo; o não-núcleo sai por diferença.

## Alternativas

- **Estender o curto prazo com o Focus até o fim do ano seguinte**: cola a projeção no Focus.
- **Reduzir a inércia** (peso da inflação passada): atenua, mas vale para qualquer choque.
- **Usar os núcleos do BCB** (média dos núcleos): medida conhecida, mas sem a contrapartida de não-núcleo para fechar o IPCA.

## Consequências

- O modelo ganha uma equação e uma observável; o satélite de IPCA sugere IPCA cheio e núcleo.
- IPCA cheio, IPCA 12 meses e não-núcleo usam o mesmo choque de oferta: só um tune por trimestre entre eles.
- Os pesos dos grupos são fixos ([ADR 0019](0019-nucleo-com-pesos-fixos.md)).

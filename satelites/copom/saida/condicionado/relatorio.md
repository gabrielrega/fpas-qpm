# Copom

<span class='sub'>Edição 2026-12-11 · condicionado (casa: 2026-12-2-gabriel-rega-202612170805.resultado.json) · meta até R8/2026; Focus de 11/12/2026 · gerada em 2026-12-17 08:55 UTC</span>

> O que o Copom faz nas próximas reuniões, e o que isso dá de Selic média por trimestre?

## Destaques

- Próxima reunião (R1/2027): manutenção com 62% de probabilidade
- Meta mediana de 11,50% depois da R8/2027 (média simulada 11,41%, faixa de 90% de 8,75 a 14,00)
- Selic efetiva média de 13,51% em 2027T1
- Focus para a R8/2027: 13,00%
- Condicionado à expectativa de inflação e à atividade da projeção da casa (2026-12-2-gabriel-rega-202612170805.resultado.json).

![Meta Selic por reunião](grafico-1.png)

*Faixa de 90% das trajetórias simuladas.*

## Resultados

**Próxima reunião (R1/2027, por volta de 23/01/2027)**

| Decisão | Probabilidade (%) |
|---|---|
| −0,50 p.p. | 18,4 |
| −0,25 p.p. | 14,4 |
| manutenção | 62,1 |
| +0,25 p.p. | 4,4 |
| +0,50 p.p. | 0,7 |

*Decisão anterior: manutenção. Focus: manutenção.*

**Trajetória da meta Selic**

| Reunião | Data aproximada | Decisão (mediana) | Meta mediana | Meta média | Faixa de 90% | Focus |
|---|---|---|---|---|---|---|
| R1/2027 | 23/01/2027 | manutenção | 13,75 | 13,64 | 13,25 a 13,76 | 13,75 |
| R2/2027 | 10/03/2027 | −0,25 p.p. | 13,50 | 13,43 | 12,75 a 14,00 | 13,75 |
| R3/2027 | 24/04/2027 | −0,25 p.p. | 13,25 | 13,16 | 12,00 a 14,00 | 13,75 |
| R4/2027 | 09/06/2027 | −0,50 p.p. | 12,75 | 12,83 | 11,25 a 14,25 | 13,75 |
| R5/2027 | 24/07/2027 | −0,25 p.p. | 12,50 | 12,49 | 10,74 a 14,25 | 13,50 |
| R6/2027 | 08/09/2027 | −0,25 p.p. | 12,25 | 12,12 | 10,00 a 14,00 | 13,25 |
| R7/2027 | 23/10/2027 | −0,50 p.p. | 11,75 | 11,76 | 9,25 a 14,00 | 13,00 |
| R8/2027 | 08/12/2027 | −0,25 p.p. | 11,50 | 11,41 | 8,75 a 14,00 | 13,00 |

*% a.a. Datas futuras espaçadas de 45,5 dias. Mediana, média e faixa de 4.000 cadeias de decisões simuladas (mediana arredondada a 0,25 p.p.). Focus: mediana mais recente.*

**Selic efetiva média por trimestre (para o QPM)**

| Trimestre | Média (% a.a.) | Faixa de 90% |
|---|---|---|
| 2026T4 | 13,64 | 13,64 a 13,64 |
| 2027T1 | 13,51 | 13,15 a 13,76 |
| 2027T2 | 13,04 | 11,97 a 13,96 |
| 2027T3 | 12,38 | 10,53 a 14,02 |

*Meta observada até hoje e simulada depois, menos 0,11 p.p. (diferença média entre meta e efetiva).*

**Probit ordenado: coeficientes**

| Regressor | Coeficiente (padronizado) | z | Valor hoje |
|---|---|---|---|
| exp_gap | 0,237 | 2,000 | 2,530 |
| juro_real | -0,489 | -4,740 | 8,220 |
| ativ | 0,193 | 1,950 | 1,340 |
| dprev | -0,563 | -4,420 | 0,000 |

*168 reuniões, R1/2006 a R8/2026. Coeficiente positivo: acelera as altas (ou desacelera os cortes).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| RS | 2026Q4 | 13,64 | 13,64 a 13,64 | decidida |
| RS | 2027Q1 | 13,51 | 13,15 a 13,76 | média de 4000 trajetórias |
| RS | 2027Q2 | 13,04 | 11,97 a 13,96 | média de 4000 trajetórias |
| RS | 2027Q3 | 12,38 | 10,53 a 14,02 | média de 4000 trajetórias |

## Avaliação

<span class='selo passa'>passa na avaliação</span> Critério: o probit erra menos que repetir a última decisão (RMSE da meta, pseudo-fora da amostra desde 2014) uma e quatro reuniões à frente

**Avaliação fora da amostra**

| Horizonte | Probit | Repete a última decisão | Manutenção | Focus |
|---|---|---|---|---|
| 1 reunião | 0,21 | 0,22 | 0,54 | 0,26 |
| 2 reuniões | 0,49 | 0,51 | 1,05 | 0,52 |
| 3 reuniões | 0,85 | 0,92 | 1,54 | 0,87 |
| 4 reuniões | 1,26 | 1,39 | 2,01 | 1,24 |

*Pseudo-fora da amostra desde 2014, janela expansiva, 104 reuniões. Focus na data da reunião de origem. Uma reunião à frente, a decisão mais provável acerta 66% das vezes (repetir a última: 66%; Focus na véspera: 86%).*

## Método

Probit ordenado da mudança de ritmo das decisões do Copom (decisão menos a decisão anterior, em
cinco categorias), com as reuniões desde 2006. Regressores, só com o que estava divulgado antes de
cada reunião: expectativa Focus de IPCA 12 meses menos a meta, juro real ex ante (meta Selic menos
a expectativa), crescimento do IBC-Br em 12 meses e a decisão anterior. O calendário sai do Focus
(a última coleta da expectativa de cada reunião é o dia da reunião); as reuniões futuras são
espaçadas de 45,5 dias. A projeção simula 4.000 cadeias de decisões, em que cada decisão muda o
juro real e a decisão anterior da reunião seguinte. A Selic média do trimestre combina a meta
observada, a simulada e a diferença média de 0,11 p.p. entre meta e efetiva.

No modo condicionado, a expectativa de inflação (IPCA 12 meses quatro trimestres à frente) e o
crescimento do PIB em 4 trimestres vêm da projeção da casa vigente: o satélite diz que Selic o
Copom de sempre escolheria no cenário da casa. A mediana do Focus para cada reunião aparece só como
referência.

## Fontes

- **Focus**: BCB Focus (Olinda): Selic por reunião e IPCA 12 meses
- **meta Selic**: BCB SGS 432
- **ipca12**: BCB SGS 13522
- **meta_inf**: BCB SGS 13521
- **ibc**: BCB SGS 24364
- **ptax**: BCB SGS 3698

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| meta | 2026-12-17 | 8387 |
| ipca12 | 2026-11-01 | 287 |
| ibc | 2026-10-01 | 286 |
| focus12 | 2026-12-11 | 6274 |
| meta_inf | 2026-01-01 | 24 |

*FPAS · satélite copom · só dados públicos.*

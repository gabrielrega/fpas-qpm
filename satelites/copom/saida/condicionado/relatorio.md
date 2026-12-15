# Copom

<span class='sub'>Edição 2026-12-11 · condicionado (casa: 2026-12-gabriel-rega-202612151248.resultado.json) · meta até R8/2026; Focus de 11/12/2026 · gerada em 2026-12-15 19:03 UTC</span>

> O que o Copom faz nas próximas reuniões, e o que isso dá de Selic média por trimestre?

## Destaques

- Próxima reunião (R1/2027): manutenção com 84% de probabilidade
- Meta mediana de 13,50% depois da R8/2027 (média simulada 13,10%, faixa de 90% de 10,50 a 15,25)
- Selic efetiva média de 13,61% em 2027T1
- Focus para a R8/2027: 13,00%
- Condicionado à expectativa de inflação e à atividade da projeção da casa (2026-12-gabriel-rega-202612151248.resultado.json).

![Meta Selic por reunião](grafico-1.png)

*Faixa de 90% das trajetórias simuladas.*

## Resultados

**Próxima reunião (R1/2027, por volta de 23/01/2027)**

| Decisão | Probabilidade (%) |
|---|---|
| −0,50 p.p. | 4,2 |
| −0,25 p.p. | 6,7 |
| manutenção | 84,1 |
| +0,25 p.p. | 4,6 |
| +0,50 p.p. | 0,5 |

*Decisão anterior: manutenção. Focus: manutenção.*

**Trajetória da meta Selic**

| Reunião | Data aproximada | Decisão (mediana) | Meta mediana | Meta média | Faixa de 90% | Focus |
|---|---|---|---|---|---|---|
| R1/2027 | 23/01/2027 | manutenção | 13,75 | 13,73 | 13,50 a 13,75 | 13,75 |
| R2/2027 | 10/03/2027 | manutenção | 13,75 | 13,68 | 13,25 a 14,25 | 13,75 |
| R3/2027 | 24/04/2027 | manutenção | 13,75 | 13,62 | 12,75 a 14,25 | 13,75 |
| R4/2027 | 09/06/2027 | manutenção | 13,75 | 13,53 | 12,25 a 14,50 | 13,75 |
| R5/2027 | 24/07/2027 | manutenção | 13,75 | 13,44 | 11,75 a 14,75 | 13,50 |
| R6/2027 | 08/09/2027 | manutenção | 13,75 | 13,33 | 11,25 a 15,00 | 13,25 |
| R7/2027 | 23/10/2027 | manutenção | 13,75 | 13,22 | 11,00 a 15,00 | 13,00 |
| R8/2027 | 08/12/2027 | −0,25 p.p. | 13,50 | 13,10 | 10,50 a 15,25 | 13,00 |

*% a.a. Datas futuras espaçadas de 45,5 dias. Mediana, média e faixa de 4.000 cadeias de decisões simuladas (mediana arredondada a 0,25 p.p.). Focus: mediana mais recente.*

**Selic efetiva média por trimestre (para o QPM)**

| Trimestre | Média (% a.a.) | Faixa de 90% |
|---|---|---|
| 2026T4 | 13,64 | 13,64 a 13,64 |
| 2027T1 | 13,61 | 13,40 a 13,76 |
| 2027T2 | 13,50 | 12,66 a 14,13 |
| 2027T3 | 13,33 | 11,65 a 14,63 |

*Meta observada até hoje e simulada depois, menos 0,11 p.p. (diferença média entre meta e efetiva).*

**Probit ordenado: coeficientes**

| Regressor | Coeficiente (padronizado) | z | Valor hoje |
|---|---|---|---|
| exp_gap | 0,076 | 0,650 | 2,530 |
| juro_real | -0,290 | -2,680 | 8,220 |
| ativ | 0,204 | 1,900 | 1,340 |
| dprev | -0,379 | -3,320 | 0,000 |

*168 reuniões, R1/2006 a R8/2026. Coeficiente positivo: acelera as altas (ou desacelera os cortes).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| RS | 2026Q4 | 13,64 | 13,64 a 13,64 | decidida |
| RS | 2027Q1 | 13,61 | 13,40 a 13,76 | média de 4000 trajetórias |
| RS | 2027Q2 | 13,50 | 12,66 a 14,13 | média de 4000 trajetórias |
| RS | 2027Q3 | 13,33 | 11,65 a 14,63 | média de 4000 trajetórias |

## Avaliação

<span class='selo nao_passa'>não passa na avaliação</span> Critério: o probit erra menos que repetir a última decisão (RMSE da meta, pseudo-fora da amostra desde 2014) uma e quatro reuniões à frente

**Avaliação fora da amostra**

| Horizonte | Probit | Repete a última decisão | Manutenção | Focus |
|---|---|---|---|---|
| 1 reunião | 0,50 | 0,50 | 0,59 | 2,96 |
| 2 reuniões | 0,73 | 0,73 | 0,93 | 2,93 |
| 3 reuniões | 1,00 | 1,00 | 1,24 | 2,90 |
| 4 reuniões | 1,29 | 1,32 | 1,54 | 2,86 |

*Pseudo-fora da amostra desde 2014, janela expansiva, 104 reuniões. Focus na data da reunião de origem. Uma reunião à frente, a decisão mais provável acerta 77% das vezes (repetir a última: 77%; Focus na véspera: 57%).*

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
| meta | 2026-12-15 | 4733 |
| ipca12 | 2026-11-01 | 287 |
| ibc | 2026-10-01 | 286 |
| focus12 | 2026-12-11 | 6274 |
| meta_inf | 2026-01-01 | 24 |

*FPAS · satélite copom · só dados públicos.*

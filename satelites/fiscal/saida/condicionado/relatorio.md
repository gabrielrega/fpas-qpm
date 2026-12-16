# Fiscal

<span class='sub'>Edição 10-2026 · condicionado (casa: 2026-12-gabriel-rega-202612151248.resultado.json) · NFSP até 10/2026 · gerada em 2026-12-16 01:50 UTC</span>

> Qual é o impulso fiscal e para onde vão o primário e a dívida bruta?

## Destaques

- Primário em 12 meses de −0,52% do PIB em 2026T3 (estrutural −0,36%; impulso de −0,30 p.p. em 4 trimestres)
- 2026: primário central de −0,49% do PIB (LDO efetivo −0,20%; Focus −0,50%); dívida bruta de 83,5%
- 2027: primário central de −0,62% do PIB (LDO efetivo 0,09%; Focus −0,31%); dívida bruta de 88,3%
- Condicionado ao hiato, à Selic, ao IPCA e ao PIB da projeção da casa (2026-12-gabriel-rega-202612151248.resultado.json).

![Primário do setor público consolidado, 12 meses](grafico-1.png)

*Faixa de 90% pelo erro fora da amostra da inércia com ciclo.*

![Dívida bruta do governo geral](grafico-2.png)

*Dinâmica de r − g com a Selic e o ajuste médio dos últimos três anos.*

![Impulso fiscal](grafico-3.png)

*Queda do primário estrutural em 4 trimestres; + = expansionista.*

## Resultados

**Anual (4º trimestre)**

| Ano | Primário central | Primário inércia | Meta do governo central | LDO efetivo (consolidado) | Focus primário | Dívida central | Dívida LDO | Focus dívida |
|---|---|---|---|---|---|---|---|---|
| 2026 | -0,49 | -0,49 | 0,25 | -0,20 | -0,50 | 83,50 | 83,60 | 83,75 |
| 2027 | -0,62 | -0,73 | 0,50 | 0,09 | -0,31 | 88,30 | 86,00 | 88,00 |

*% do PIB. Meta com tolerância de ±0,25 p.p.; LDO: PLDO 2027, Anexo IV (metas fiscais e trajetória da dívida); meta de 2026 da LDO 2026 (2026-04-15). O primário do Focus é o do setor público consolidado.*

**Primário e dívida por trimestre**

| Trimestre | Inércia | Central | Metas (LDO) | Estrutural (central) | Cíclico | Hiato (%) | Dívida bruta (central) |
|---|---|---|---|---|---|---|---|
| 2026T4 | -0,49 | -0,49 | -0,20 | -0,23 | -0,25 | -1,08 | 83,50 |
| 2027T1 | -0,67 | -0,65 | -0,13 | -0,22 | -0,43 | -1,31 | 84,80 |
| 2027T2 | -0,78 | -0,73 | -0,05 | -0,19 | -0,54 | -1,19 | 86,20 |
| 2027T3 | -0,74 | -0,66 | 0,02 | -0,16 | -0,50 | -1,14 | 87,40 |
| 2027T4 | -0,73 | -0,62 | 0,09 | -0,12 | -0,49 | -1,08 | 88,30 |
| 2028T1 | -0,70 | -0,53 | 0,23 | -0,07 | -0,46 | -1,00 | 89,10 |
| 2028T2 | -0,67 | -0,44 | 0,37 | -0,01 | -0,43 | -0,92 | 89,90 |
| 2028T3 | -0,64 | -0,33 | 0,51 | 0,07 | -0,40 | -0,84 | 90,60 |

*Primário do setor público consolidado em 12 meses, % do PIB, + = superávit. Central: o estrutural fecha 15% por trimestre da distância até o resultado efetivo projetado na LDO. Dívida bruta do governo geral, % do PIB, fim do trimestre.*

**Primário estrutural e impulso fiscal**

| Trimestre | Observado | Cíclico | Estrutural | Impulso |
|---|---|---|---|---|
| 2024T4 | -0,40 | 0,39 | -0,79 | -1,64 |
| 2025T1 | -0,11 | 0,52 | -0,63 | -1,75 |
| 2025T2 | 0,15 | 0,57 | -0,42 | -2,07 |
| 2025T3 | -0,26 | 0,40 | -0,66 | -1,73 |
| 2025T4 | -0,43 | 0,24 | -0,67 | -0,12 |
| 2026T1 | -1,05 | 0,11 | -1,16 | 0,53 |
| 2026T2 | -1,18 | 0,00 | -1,18 | 0,77 |
| 2026T3 | -0,52 | -0,16 | -0,36 | -0,30 |

*% do PIB, 12 meses. Cíclico = 0,42 × hiato médio de 4 trimestres do IBC-Br. Impulso: queda do estrutural em 4 trimestres (+ = expansionista).*

**Elasticidade cíclica**

| Estatística | Valor |
|---|---|
| Elasticidade (p.p. do PIB por 1% de hiato) | 0,419 |
| Erro-padrão | 0,087 |
| R² | 0,237 |
| Trimestres | 80,000 |
| Ajuste médio da dívida (p.p. por trimestre) | -0,626 |

*MQO das variações em 4 trimestres do primário e do hiato médio, sem 2020–21. O ajuste da dívida é a média dos últimos 12 trimestres do que a conta de r − g com a Selic não explica (taxa implícita abaixo da Selic, câmbio, ajustes patrimoniais).*

## Sugestões para o QPM

| Variável | Trimestre | Valor | Banda de 90% | Detalhe |
|---|---|---|---|---|
| PRIM_T | 2026Q4 | -0,49 | -1,34 a 0,37 | convergência parcial à LDO |
| PRIM_T | 2027Q1 | -0,65 | -2,08 a 0,79 | convergência parcial à LDO |
| PRIM_T | 2027Q2 | -0,73 | -2,98 a 1,51 | convergência parcial à LDO |
| PRIM_T | 2027Q3 | -0,66 | -3,97 a 2,66 | convergência parcial à LDO |
| PRIM_T | 2027Q4 | -0,62 | -4,81 a 3,57 | convergência parcial à LDO |
| PRIM_T | 2028Q1 | -0,53 | -5,47 a 4,40 | convergência parcial à LDO |
| PRIM_T | 2028Q2 | -0,44 | -5,85 a 4,97 | convergência parcial à LDO |
| PRIM_T | 2028Q3 | -0,33 | -5,75 a 5,09 | convergência parcial à LDO |

## Avaliação

<span class='selo premissa'>premissa, sem avaliação fora da amostra</span> Critério: premissa: trajetória do primário ancorada no resultado efetivo projetado na LDO, com convergência parcial; o erro fora da amostra da inércia dá a banda

**Avaliação fora da amostra**

| Horizonte | Inércia com ciclo | Inércia | Origens |
|---|---|---|---|
| 1 trimestre | 0,52 | 0,56 | 50,00 |
| 2 trimestres | 0,87 | 0,95 | 49,00 |
| 3 trimestres | 1,37 | 1,46 | 48,00 |
| 4 trimestres | 2,02 | 2,23 | 47,00 |
| 5 trimestres | 2,55 | 2,88 | 46,00 |
| 6 trimestres | 3,00 | 3,37 | 45,00 |
| 7 trimestres | 3,29 | 3,61 | 44,00 |
| 8 trimestres | 3,30 | 3,64 | 43,00 |

*Pseudo-fora da amostra desde 2012, sem alvos em 2020–21. A âncora da LDO não tem histórico avaliável: o cenário central é premissa. O hiato HP usa a amostra toda, o que favorece um pouco a variante com ciclo.*

## Método

Primário do setor público consolidado em 12 meses (NFSP primária com o sinal trocado), dividido em
componente cíclico e estrutural. O cíclico é a elasticidade ao hiato vezes o hiato médio de quatro
trimestres; a elasticidade sai de MQO das variações em quatro trimestres (sem 2020–21), e o hiato é o
do IBC-Br pelo filtro HP. O impulso fiscal é a queda do estrutural em quatro trimestres.

Projeção: no cenário central, o estrutural fecha 15% por trimestre da distância até a âncora da LDO
(resultado efetivo projetado do governo central mais regionais, já com as despesas fora da meta), e o
cíclico segue o hiato projetado (AR(1) do hiato do IBC-Br no modo independente; hiato da casa no
condicionado). Os cenários de inércia (estrutural parado) e de metas (âncora da LDO) cercam o central.
A dívida bruta segue a dinâmica de r − g com a Selic, mais o ajuste médio dos últimos três anos que a
conta com a Selic não explica. No modo independente, Selic, IPCA e PIB vêm das medianas anuais do
Focus; no condicionado, da projeção da casa.

## Fontes

- **nfsp_prim**: BCB SGS 5793
- **nfsp_prim_gc**: BCB SGS 5783
- **nfsp_nom**: BCB SGS 5727
- **dbgg**: BCB SGS 13762
- **ibc**: BCB SGS 24364
- **selic**: BCB SGS 4189
- **ipca**: BCB SGS 433
- **focus**: BCB Focus (Olinda), 2026-12-11

## Conjunto de informação

| Série | Último dado | Observações |
|---|---|---|
| nfsp_prim | 2026-10-01 | 288 |
| nfsp_prim_gc | 2026-10-01 | 322 |
| nfsp_nom | 2026-10-01 | 288 |
| dbgg | 2026-10-01 | 239 |
| ibc | 2026-10-01 | 286 |
| selic | 2026-12-01 | 324 |
| ipca | 2026-11-01 | 323 |

*FPAS · satélite fiscal · só dados públicos.*

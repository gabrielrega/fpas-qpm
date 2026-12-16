# ADR 0042 — Contas externas: razões ao PIB em dólares paradas, elasticidades só como sensibilidade

- **Status:** Aceita (implementada na 1.14.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 4 (satélite "Contas externas" e bloco a jusante "Contas externas"); aplica o [ADR 0022](0022-blocos-a-jusante.md)

## Contexto

Clientes pedem conta corrente, balança comercial, investimento direto e necessidade de financiamento externo coerentes com o câmbio e a atividade do cenário. O roadmap previa um modelo de fluxos com hiato, câmbio real e termos de troca.

## Decisão

- **Dados:** balanço de pagamentos do BCB (BPM6) por trimestre, em dólares: exportações e importações de bens, serviços, rendas primária e secundária e investimento direto no país; PIB de 12 meses em reais, PTAX, IC-Br em dólares e IBC-Br.
- **Projeção central:** cada fluxo repete a razão ao PIB de 12 meses em dólares do mesmo trimestre do ano anterior. O PIB em dólares segue o PIB nominal e o câmbio do Focus (satélite, independente) ou da casa (satélite condicionado e bloco a jusante). O câmbio e a atividade mudam os valores em dólares, não as razões.
- **Sensibilidade:** elasticidades das exportações ao IC-Br em dólares (0,8) e das importações à atividade (4,4) e ao câmbio (−0,2), MQO das variações em 4 trimestres desde 2004 sem 2020–21, para medir o efeito de câmbio, PIB e commodities.
- **Satélite:** `satelites/contas_externas`, sem tunes; a edição grava o ponto de partida que o bloco a jusante lê. A conta (`blocos.contas_externas.simular`) é uma só, usada pelos dois.
- **Bloco a jusante:** `blocos.contas_externas`, tabela anual com balança de bens, transações correntes, investimento direto e necessidade de financiamento em % do PIB e transações correntes em US$ bilhões.

## Resultado

Transações correntes em % do PIB, fora da amostra desde 2012, condicional às premissas realizadas, RMSE em p.p.:

| Horizonte | Razões paradas | Elasticidades | Passeio aleatório |
|---|---|---|---|
| 4 trimestres | 1,06 | 1,78 | 1,12 |
| 8 trimestres | 1,34 | 2,88 | 1,48 |

As elasticidades erram mais que o passeio aleatório mesmo com a atividade, o câmbio e as commodities realizados (testados também sem constante e com razões ao PIB para serviços e rendas). As razões paradas, que guardam a sazonalidade do ano anterior, ganham do passeio aleatório.

## Alternativas

- **Elasticidades na projeção central:** pioraram a projeção; ficam como ordem de grandeza.
- **Termos de troca e demanda externa nas exportações:** a FUNCEX (Ipeadata) não é alcançada nesta máquina de desenvolvimento e a demanda mundial pede outra coleta; ficam para uma revisão das elasticidades.
- **Hiato do QPM no lugar do IBC-Br:** amarraria o satélite à vintage; o IBC-Br mantém o satélite independente.

## Consequências

- As contas externas projetadas mudam pouco em % do PIB; o cenário entra pelos valores em dólares e pela sensibilidade.
- Sem edição do satélite, o bloco não aparece e a rodada registra o aviso; no laboratório o satélite roda antes da rodada.
- Workflow `satelite-contas-externas.yml`, dias úteis às 11h43 e depois de cada congelamento.

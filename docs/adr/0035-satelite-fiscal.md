# ADR 0035 — Satélite fiscal: primário estrutural e convergência parcial às metas da LDO

- **Status:** Aceita (implementada na 1.10.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 3 (satélite "Fiscal")

## Contexto

O bloco fiscal do modelo central ([ADR 0034](0034-bloco-fiscal-e-credibilidade.md)) projeta o primário por uma regra simples, que reage pouco à dívida. A política fiscal de verdade segue metas anuais (arcabouço, LDO), com despesas fora da meta e cumprimento parcial. O analista precisa de uma trajetória de primário com fonte própria para os tunes de `PRIM_T`, de uma leitura do impulso fiscal e da dívida, e de comparar com a LDO e o Focus.

## Decisão

- **Dados:** NFSP primária do setor público consolidado e do governo central em 12 meses (SGS 5793 e 5783), NFSP nominal (5727), DBGG (13762), IBC-Br (24364), Selic (4189) e IPCA (433); medianas anuais do Focus para comparar e como premissa do modo independente; metas e resultado efetivo projetado da LDO em `satelites/fiscal/premissas.toml`, atualizado à mão a cada LDO (dado público).
- **Ciclo:** componente cíclico = elasticidade × hiato médio de 4 trimestres do IBC-Br (filtro HP). A elasticidade sai de MQO das variações em 4 trimestres, sem 2020–21: 0,42 p.p. do PIB por 1% de hiato (erro-padrão 0,09). Estrutural = observado − cíclico; impulso = queda do estrutural em 4 trimestres.
- **Projeção (cenário central):** o estrutural parte do último mês publicado e fecha 15% por trimestre da distância até a âncora da LDO — o resultado efetivo projetado (governo central mais regionais), que já desconta as despesas fora da meta. O cíclico segue o hiato projetado (AR(1) do hiato do IBC-Br, ou o da casa no modo condicionado). Inércia e metas cercam o central.
- **Dívida:** dinâmica de r − g com a Selic, mais o ajuste médio dos últimos 12 trimestres que essa conta não explica (taxa implícita abaixo da Selic, câmbio, ajustes patrimoniais: −0,6 p.p. por trimestre hoje).
- **Ponte:** sugere `PRIM_T` nos 8 trimestres, com banda de 90% pelo erro fora da amostra da inércia com ciclo. A dívida não é sugerida: no QPM ela é endógena.
- **Status da avaliação: premissa.** A âncora da LDO não tem histórico avaliável; o que se avalia é a parte estatística (inércia com ciclo contra inércia pura).

## Resultado

Avaliação fora da amostra desde 2012 (sem alvos em 2020–21), RMSE do primário em 12 meses, p.p. do PIB:

| Horizonte | 1 | 2 | 4 | 8 |
|---|---|---|---|---|
| Inércia com ciclo | 0,52 | 0,87 | 2,02 | 3,30 |
| Inércia | 0,56 | 0,95 | 2,24 | 3,64 |

Edição de dezembro de 2026 (NFSP até outubro): primário central de −0,50% do PIB em 2026 e −0,43% em 2027 (LDO efetivo: −0,20% e 0,09%; Focus: −0,50% e −0,31%); dívida bruta de 83,4% e 87,3% (Focus: 83,8% e 88,0%).

## Alternativas

- **Metas da LDO como projeção:** o governo central cumpriu a meta formal nos últimos anos só com as despesas excepcionadas; o resultado efetivo ficou abaixo. Usar a meta como central superestimaria o primário.
- **Focus como projeção:** é o consenso, mas virar tune do QPM seria preencher a projeção com o Focus; fica como comparação.
- **Velocidade de convergência estimada:** exigiria o histórico das metas e das projeções efetivas de cada LDO, com as mudanças de regra; fica para uma revisão, com a avaliação ex post das sugestões aplicadas.
- **Cenários da IFI como âncora:** independentes e públicos, mas em PDF e sem série; podem entrar no `premissas.toml` como cenário alternativo.
- **Receita e despesa (RTN do Tesouro):** decomposição mais rica do impulso, mas o portal do Tesouro precisa de coleta própria; fica para uma próxima versão.

## Consequências

- A velocidade de 15% por trimestre é julgamento e está na ficha e no relatório; a avaliação ex post das sugestões aplicadas (`qpm.avaliar.uso_satelites`) dirá se ela é otimista.
- O `premissas.toml` precisa ser atualizado a cada LDO (abril) e a cada mudança de meta; o workflow refaz a edição quando ele muda.
- O hiato HP usa a amostra toda, o que favorece um pouco a variante com ciclo na avaliação.

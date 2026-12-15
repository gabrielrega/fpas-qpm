# ADR 0026 — Satélite Copom: probit ordenado do ritmo das decisões, calendário pelo Focus

- **Status:** Aceita (implementada na 1.4.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (satélites)

## Contexto

A Selic dos próximos trimestres é um dos tunes mais frequentes da casa e, até aqui, vinha do julgamento ou, por atalho, do Focus. O [ADR 0007](0007-sem-curto-prazo-automatico.md) pede modelos próprios para o curto prazo, e o roadmap previa um probit ordenado das decisões do Copom.

## Decisão

- **Unidade:** a reunião do Copom, desde 2006 (oito por ano). O calendário sai do próprio Focus: a última data de coleta da expectativa de cada reunião é o dia da reunião. A decisão é a meta Selic (SGS 432) oito dias depois menos a meta no dia da reunião. As reuniões futuras são espaçadas de 45,5 dias.
- **Variável modelada: a mudança de ritmo** (decisão menos a decisão anterior), em cinco categorias (−0,50 ou menos, −0,25, 0, +0,25, +0,50 ou mais). Um probit ordenado das próprias decisões, em sete categorias, perdia para "repetir a última decisão" fora da amostra; o do ritmo ganha em todos os horizontes de 1 a 4 reuniões.
- **Regressores** só com o que estava divulgado antes de cada reunião: expectativa Focus de IPCA 12 meses menos a meta, juro real ex ante (meta menos a expectativa), crescimento do IBC-Br em 12 meses e a decisão anterior. O IPCA 12 meses divulgado e o câmbio foram testados e não melhoraram a previsão.
- **Projeção:** 4.000 cadeias de decisões simuladas, em que cada decisão muda o juro real e a decisão anterior da reunião seguinte. O painel mostra a probabilidade de cada decisão na próxima reunião, a trajetória mediana, a média e a faixa de 90%. A trajetória "da decisão mais provável a cada reunião" foi descartada: como manter o ritmo é sempre a categoria mais provável, ela congela o ritmo atual e não representa as simulações.
- **Ponte para o QPM:** Selic efetiva média dos quatro próximos trimestres (meta observada até hoje, simulada depois, menos 0,11 p.p.), com banda de 90%.
- **Modo condicionado:** expectativa de inflação (IPCA 12 meses da casa quatro trimestres à frente) e atividade (PIB em 4 trimestres da casa) tirados da projeção da casa: que Selic o Copom de sempre escolheria no cenário da casa.
- **Focus e curva de DI só como referência**, nunca como regressor: o satélite precisa dizer algo diferente do mercado.
- **Avaliação:** pseudo-fora da amostra desde 2014, janela expansiva; passa se o RMSE da meta for menor que o de repetir a última decisão uma e quatro reuniões à frente.

## Alternativas

- **Regra de Taylor contínua** na Selic: não respeita a natureza discreta das decisões nem dá probabilidades por reunião.
- **Probit das decisões em sete categorias:** pior que a persistência fora da amostra (ver acima).
- **Calendário oficial do Copom** (site do BCB): mais preciso para as datas futuras, mas fora das fontes já usadas na coleta; o erro de uma semana muda pouco a média trimestral.
- **Usar a mediana do Focus para a reunião como regressor:** melhoraria o acerto de curtíssimo prazo, mas tornaria o satélite uma cópia do mercado.

## Consequências

- Com as variáveis exógenas constantes (modo independente), a simulação reflete só a dinâmica do juro real e do ritmo; o modo condicionado é o que conversa com a projeção da casa.
- O acerto da decisão uma reunião à frente fica abaixo do Focus na véspera, que tem a comunicação do BC: o satélite é mais útil para trajetória do que para a próxima reunião.
- Sem skill correspondente: a especificação vive só no FPAS.

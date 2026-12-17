# ADR 0048 — Opções de projeção do câmbio e BEER como tendência

- **Status:** Aceita (implementada na 1.20.0)
- **Data da decisão:** 2026-12-17
- **Origem:** pedido de opções de projeção para o satélite de câmbio, com um modelo BEER; complementa o [ADR 0027](0027-satelite-cambio.md) e o [ADR 0018](0018-cambio-real-bilateral-e-nominal-por-identidade.md)

## Contexto

O satélite de câmbio decompõe o passado (BVAR diário) e só sugere o câmbio médio do trimestre corrente, pelo passeio aleatório. Para além do trimestre corrente, o câmbio da projeção vinha do QPM (paridade descoberta com o hiato do câmbio real voltando a zero) ou de tunes escritos à mão. Faltavam trajetórias alternativas com base explícita e um jeito de levar ao modelo uma visão de equilíbrio do câmbio real, que no QPM é o `L_Z_BAR`, uma tendência que o filtro estima só pelos próprios dados do câmbio.

## Decisão

- **Quatro opções no satélite de câmbio** (`satelites/cambio/projecao.py`), todas a partir da PTAX do último dia, para o câmbio médio dos oito trimestres depois do corrente:
    - **passeio aleatório**;
    - **a termo**: paridade coberta, com a curva prefixada do Tesouro Direto (Nelson-Siegel do satélite de curva) e os Treasuries de 3 meses a 3 anos;
    - **BEER**: câmbio real bilateral (o `L_Z` da base do QPM) cointegrado com termos de troca (Funcex, Ipeadata), produtividade relativa (PIB por ocupado, Brasil sobre EUA), ativos externos líquidos (% do PIB, posição de investimento internacional) e diferencial de juro real ex ante (Selic menos Focus 12 meses, contra Fed funds menos a inflação esperada do Fed de Cleveland). Os três fundamentos mais ruidosos entram em média móvel de quatro trimestres. Equação de longo prazo por MQO dinâmico (um avanço e uma defasagem), volta ao equilíbrio por um modelo de correção de erros e passagem ao nominal pelo diferencial de inflação esperada;
    - **combinação**: média simples dos logs das três.
- **Avaliação fora da amostra** com origens trimestrais desde 2012T4, BEER reestimado a cada origem, RMSE por horizonte e Diebold-Mariano contra o passeio aleatório, na edição de cada dia.
- **Sugestões por opção.** Cada opção sugere `S` nos oito trimestres; o painel agrupa as sugestões por satélite e opção (`opcao` em `fpas.satelite.sugestao`), e o analista aplica um grupo de uma vez.
- **BEER como tendência.** `L_Z_BAR` passa a ser tunável (choque `SHK_L_Z_BAR`). A opção BEER sugere o `L_Z_BAR` do primeiro trimestre da projeção igual ao BEER do último trimestre com fundamentos, com a banda de 90% do nível estimado. O modelo leva a tendência adiante com o drift dele; a trajetória nominal do BEER é uma sugestão separada.
- **Sem pesos estimados na combinação** e sem previsão dos fundamentos (ficam no último valor): com 50 origens, pesos estimados e fundamentos projetados acrescentam ruído.

## Alternativas consideradas

- **BEER como mais uma trajetória de `S`, sem tocar o modelo.** Mais simples, mas deixa o equilíbrio do modelo sem relação com os fundamentos; a escolha foi pela tendência.
- **BEER multilateral (câmbio efetivo real do BIS ou do BCB).** É o alvo usual na literatura, mas o QPM é bilateral (ADR 0018); a ponte pediria outra conversão.
- **Fundamentos alternativos.** PIB per capita no lugar do PIB por ocupado deu coeficientes menos estáveis; sem a produtividade, o resíduo da equação de longo prazo fica muito mais persistente e o BEER erra mais que o passeio em 4 e 8 trimestres.
- **Dois avanços e defasagens no MQO dinâmico.** Com a amostra até 2010–2012, há quase tantos coeficientes quanto trimestres; um avanço e uma defasagem e origens desde 2012T4 evitam a matriz quase singular.
- **Curva de swaps DI para o a termo.** Melhor que o Tesouro na ponta curta, mas sem série pública longa; a curva do Tesouro já é a do satélite de curva.

## Consequências

- Na edição de 16/12/2026, o RMSE do log da PTAX média em 4 trimestres foi de 15,0% no passeio aleatório, 14,7% no a termo, 14,6% no BEER e 14,3% na combinação; em 8 trimestres, 23,4%, 20,2%, 20,6% e 20,0%. Nenhuma diferença é significativa a 5%; o BEER perde do passeio em 1 trimestre (4,6% contra 4,2%). As opções valem como alternativas com base explícita, não como previsão melhor.
- Na estimação com a amostra toda, a produtividade relativa e o diferencial de juro real têm o sinal esperado e são significativos; termos de troca e ativos externos líquidos não são. O ADF do resíduo (−4,2) fica abaixo dos valores críticos de cointegração com quatro regressores (perto de −4,4 a 10%): a evidência de cointegração é fraca, e a meia-vida estimada do desvio (4 trimestres) deve ser lida com cuidado.
- A avaliação usa os fundamentos de hoje (PIB, posição de investimento e termos de troca revistos), vantagem pequena para o BEER.
- O satélite de câmbio coleta 14 séries a mais (SGS, FRED e Ipeadata); se a coleta ou a estimação falhar, a edição sai só com a decomposição e um aviso.
- `L_Z` e `L_Z_BAR` entram na lista de séries do painel (`modelo.ROTULOS`), para a grade de tunes mostrar o valor da base.

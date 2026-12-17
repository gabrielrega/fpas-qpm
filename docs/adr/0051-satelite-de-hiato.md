# ADR 0051 — Conjunto de estimativas do hiato

- **Status:** Aceita (implementada na 1.23.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 5 do roadmap (satélite "Conjunto de estimativas do hiato"); pré-requisito do bloco "mercado de trabalho no filtro"

## Contexto

O hiato do QPM sai do filtro univariado (PIB, inflação e as demais observáveis de produção, [ADR 0012](0012-filtro-univariado.md)). Faltava conferir esse hiato contra outras medidas e saber quanto cada uma revisa na ponta.

## Decisão

- **Cinco medidas,** todas com a base da vintage mais recente:
    - o filtro do QPM;
    - o filtro com desemprego e NUCI observados (multivariado);
    - o filtro HP (λ = 1.600) no log do PIB;
    - a NUCI menos a média;
    - a desocupação menos a tendência HP.
- **Mesma escala:** a NUCI e a desocupação passam para a escala do hiato pela regressão no hiato HP. O painel mostra a faixa entre a menor e a maior medida.
- **Avaliação na hora:** em cada origem desde 2010T4, cada medida usa só os dados até ali. Ela prevê a variação do núcleo em 4 trimestres por uma regressão com os alvos já conhecidos, contra a média histórica. A tabela também mostra a revisão entre a medida na hora e a final.
- **Sem tunes:** o satélite é conferência do `L_GDP_GAP`. Ele roda depois de cada rodada automática.

## Alternativas consideradas

- **Função de produção:** pede estoque de capital trimestral, sem série pública atualizada com histórico. Fica para depois.
- **Média das medidas como tune do hiato:** misturaria medidas que, na avaliação, não preveem a inflação melhor que a média.

## Consequências

- **Nenhuma medida prevê a variação do núcleo em 4 trimestres melhor que a média histórica,** em 45 origens desde 2010T4, e nenhuma diferença é significativa. O RMSE da média é de 1,84 p.p. Nas medidas, fica em 1,98 no QPM, 2,06 no multivariado, 2,00 no HP, 1,85 na NUCI e 2,26 no desemprego. O satélite não passa no próprio critério. O hiato, sozinho, diz pouco da inflação à frente, e o QPM depende também das expectativas e da inércia.
- **Revisão RMS na hora contra a final:** 1,46 p.p. no QPM, 1,45 no multivariado, 2,12 no HP, 0,99 na NUCI e 1,78 no desemprego. A NUCI é a medida mais estável na ponta, e o HP a menos estável.
- **Na vintage de 17/12/2026, hiato do 3T26:** QPM +0,5%, com faixa de −1,2% (HP) a +1,9% (multivariado). A mediana também fica em +0,5%.
- **Insumo do teste do mercado de trabalho no filtro:** a revisão do multivariado é igual à do univariado, e o multivariado não prevê melhor a inflação. Isso não justifica, por si, trocar o filtro.

# ADR 0023 — Leque de incerteza analítico, com a mesma largura na base e na casa

- **Status:** Aceita (implementada na 1.3.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (blocos centrais)

## Contexto

A projeção da casa era um ponto. O modelo já tem o que é preciso para dizer quão incerta ela é: a covariância do estado no último trimestre (o filtro de Kalman a calcula) e as variâncias dos choques. Sem uma medida de incerteza, uma diferença de 0,3 p.p. entre casa e Focus parece tão relevante quanto uma de 2 p.p., e não há como conferir depois se o modelo erra mais ou menos do que diz.

## Decisão

- **Conta analítica, não simulação.** A covariância do erro de projeção é ``Σ(h) = P·Σ(h−1)·P' + Q·diag(σ²)·Q'``, a partir de ``Σ(0) = P0``, a covariância filtrada do estado no último trimestre, condicionada ao câmbio nominal observado (a PTAX). As faixas trimestrais são ``exibir(x ± z·dp)``, exatas porque a conversão para a unidade exibida é monótona. As contas anuais (PIB médio, IPCA dezembro sobre dezembro, Selic no fim do ano, câmbio de dezembro, médias) usam o método delta com as covariâncias entre horizontes ``P^(a−b)·Σ(b)``.
- **Mesma largura na base e na casa.** O modelo é linear e os tunes entram como choques fixos; a incerteza em torno da trajetória da casa é a mesma da base, só recentrada. Os trimestres com tune não ficam sem incerteza: o tune é julgamento, não informação.
- **Faixas de 50%, 70% e 90%**; o painel mostra 70% e 90%, e o relatório, 70%.
- **Gravado na vintage** (``solucao.P0`` e ``leque_base``) e no resultado congelado (``leque``). O navegador refaz a conta para a versão em montagem (`site/motor.js`, com teste de paridade).
- **Calibração conferida ex post:** a avaliação de cada rodada registra se o realizado caiu dentro das faixas.

## Alternativas

- **Monte Carlo** de choques e estado inicial: mais flexível (permitiria não linearidades), mas desnecessário num modelo linear e pesado para o navegador.
- **Faixas condicionais aos tunes** (variância zero nos trimestres tunados): tratariam o julgamento como certo e estreitariam a faixa justamente onde a casa mais arrisca.
- **Faixas empíricas** a partir dos erros passados da casa ou do Focus: só serão possíveis com um histórico de rodadas; ficam como referência para a avaliação.
- **Leque assimétrico de julgamento** (estilo Banco da Inglaterra): exige uma decisão do analista sobre o balanço de riscos a cada rodada; pode vir depois como tune de risco.

## Consequências

- As faixas dependem das variâncias calibradas dos choques, que não foram estimadas; elas tendem a ser largas para a inflação (o choque de alimentos e administrados tem desvio de 4 p.p.). A estimação das variâncias (Fase 5) e a cobertura observada na avaliação ex post vão dizer se é preciso recalibrar.
- Não entram a incerteza dos parâmetros nem a do julgamento.
- A vintage ficou maior (a matriz P0 tem 57 × 57 números).

# ADR 0034 — Bloco fiscal, credibilidade endógena e Focus 12 meses no filtro

- **Status:** Aceita (implementada na 1.10.0); muda a equação do prêmio de risco do modelo canônico ([ADR 0001](0001-qpm-canonico-calibrado.md)), a da meta percebida ([ADR 0006](0006-meta-percebida.md)) e reestima os desvios do [ADR 0033](0033-desvios-dos-choques-estimados.md)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 3 (blocos centrais "Fiscal" e "Expectativas e credibilidade")

## Contexto

A política fiscal só entrava na projeção por julgamento, como tune no prêmio de risco ou no hiato. O prêmio e o juro neutro não tinham relação com a dívida, e a meta percebida era exógena: não reagia a anos seguidos de inflação acima dela. O Focus entrava só pela meta de três anos à frente, sem usar a expectativa de 12 meses, que é a que mais informa sobre o juro real ex ante.

## Decisão

Bloco fiscal central, em % do PIB:

- **Primário estrutural** `PRIM` com persistência alta (0,97) e reação fraca à dívida acima da de longo prazo (`f_div` = 0,03), em torno do primário que estabiliza a dívida, `prim_ss = div_ss·(r̄ − g)/100` (3,6% do PIB com DBGG de 80% e juro real neutro de 6,5%).
- **Primário observado** `PRIM_T` = estrutural + componente cíclico (`f_cic`·hiato). A série é a NFSP primária do setor público consolidado em 12 meses (SGS 5793, com o sinal trocado: + = superávit), o conceito das metas fiscais e do Focus.
- **Impulso fiscal** `IMP` = queda do primário estrutural em 4 trimestres, com peso `b5` = 0,10 na curva IS.
- **Dívida bruta** `DIV` (DBGG, SGS 13762) pela dinâmica de r − g: `DIV = DIV₋₁ + div_ss/400·(i − π − g) − PRIM_T/4 + ajuste patrimonial`.
- **Prêmio de risco** ligado à dívida acima de `div_ss` (`f_prem` = 0,03 p.p. por p.p.) e ao primário abaixo do que estabiliza a dívida (`f_prim` = 0,25 p.p. por p.p.).

Expectativas:

- **Credibilidade endógena:** a meta percebida sobe quando a inflação de 12 meses fica acima dela (`c_cred` = 0,02 por trimestre).
- **Focus 12 meses observado** (`E12`, Olinda, série suavizada, média do trimestre), igual à inflação de 12 meses esperada pelo modelo mais uma cunha `SHK_E12`.

`PRIM_T`, `DIV` e `D4L_CPI_TAR` ficam tunáveis. Os desvios dos choques foram reestimados com as observáveis novas pelo método do ADR 0033; os três choques novos entram com priori centrada na calibração inicial (0,40, 1,50 e 0,50).

## Resultado

Teste de 15/12/2026, origens de 2012 em diante, sem alvos em 2020–21 (erro quadrático médio em p.p.):

| | 1.9.0 | 1.10.0 |
|---|---|---|
| IPCA 4 / 8 trimestres | 2,30 / 2,88 | 2,34 / 3,01 |
| Selic 4 / 8 trimestres | 2,02 / 3,66 | 2,06 / 3,62 |
| PIB 4 / 8 trimestres | 3,26 / 3,08 | 3,16 / 3,05 |
| Cobertura da faixa de 70% a 4 tri (IPCA / Selic / PIB) | 77% / 72% / 68% | 77% / 68% / 68% |

O ganho é de conteúdo, não de erro: a precisão fica praticamente igual, e a projeção passa a carregar a dívida e o primário. Na vintage de 15/12 (último dado 3T26), o prêmio de risco filtrado sobe de 6,3 para 6,5 p.p., a Selic de longo prazo fica 0,9 p.p. acima (10,7% contra 9,8% em 16 trimestres) e a dívida bruta vai de 82,5% para perto de 98% do PIB em quatro anos, com o primário estrutural subindo devagar de −0,5% para 1,2%.

O componente cíclico do primário foi zerado (`f_cic` = 0): com 0,20, o filtro passava a ler o primário como sinal do hiato e o erro do PIB a 4 trimestres subia de 3,2 para 3,7 p.p. A ciclicidade do primário fica para o satélite fiscal.

## Alternativas

- **Dívida líquida (DLSP) no lugar da bruta:** mais curta como referência de mercado hoje e sensível ao câmbio pelas reservas; a DBGG é a que o mercado e o arcabouço acompanham.
- **Prêmio pelo CDS ou pela curva:** exigiria dado de mercado fora do SGS (CDS não é público); fica para o satélite de curva da Fase 4.
- **Regra fiscal explícita (arcabouço):** a regra muda com a LDO e tem exceções; a reação fraca à dívida mais tunes no primário dão o mesmo resultado sem prender o modelo a uma regra que pode mudar. O satélite fiscal traduz o arcabouço em sugestões de tune.
- **Focus 12 meses como tune ou só como comparação:** perde a informação que o Focus traz sobre o juro real ex ante; observado com cunha, ele informa o filtro sem obrigar o modelo a reproduzi-lo.
- **Credibilidade só por tune na meta percebida:** era o que havia; a regra endógena leva para a projeção o custo de a inflação ficar acima da meta.

## Consequências

- Novo autovalor lento (≈ 0,996): a dívida volta devagar ao longo prazo. O teste do estado estacionário passa a iterar mais.
- A dívida paga a Selic no modelo; a taxa implícita, mais baixa (títulos prefixados e indexados, reservas), fica no choque da dívida, e por isso a dívida projetada sobe mais rápido que na LDO e perto do Focus. O satélite fiscal mostra a conta com o ajuste histórico.
- O primário é o do setor público consolidado e a dívida, a bruta do governo geral: a diferença (estatais, cerca de 0,1% do PIB) entra no choque da dívida. A dívida não separa as operações compromissadas; ajustes patrimoniais (câmbio, devoluções de bancos públicos) entram no choque `SHK_DIV`.
- A decomposição por choques ganha os grupos Fiscal e Expectativas de mercado.
- A vintage muda (o código do modelo entra na assinatura); a primeira rodada depois do merge grava uma vintage nova, com os desvios reestimados.

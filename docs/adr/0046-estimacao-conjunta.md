# ADR 0046 — Estimação conjunta do núcleo, com janela reservada

- **Status:** Aceita (implementada na 1.18.0)
- **Data da decisão:** 2026-12-16
- **Origem:** revisão geral de 16/12/2026 (item 3); `analises/estimacao_conjunta.py` e `analises/teste_estimacao.py`. Substitui os valores escolhidos um a um nos ADRs [0010](0010-cambio-real-fora-da-is.md) e [0013](0013-ancoras-pelo-teste-fora-da-amostra.md) e nas decisões seguintes de calibração; reestima os desvios do [ADR 0033](0033-desvios-dos-choques-estimados.md) junto com os parâmetros.

## Contexto

Até a 1.17.0, os parâmetros do núcleo foram escolhidos um de cada vez, cada um pelo menor erro fora da amostra na mesma janela (origens 2012T4–2024T4), com os demais fixos e os desvios dos choques estimados à parte. A revisão de 16/12/2026 encontrou três problemas:

- **Escolhas desatualizadas:** com o modelo da 1.14.0, ρn = 0 e a4 = 0 já projetavam melhor que os 0,6 e 0,25 escolhidos no ADR 0013.
- **Janela usada várias vezes:** a mesma janela serviu a todas as decisões. Na prática, ela deixou de estar fora da amostra.
- **Desempenho fraco:** o núcleo empatava, ou perdia, para um AR(1) na inflação.

## Decisão

- **Estimação conjunta por máximo a posteriori** da verossimilhança do filtro de Kalman, com 17 parâmetros estruturais e os desvios de todos os choques livres (`analises.estimacao_conjunta`). As prioris ficam centradas na calibração anterior: beta (desvio 0,10, menor perto das bordas) para persistências e pesos, gama (desvio relativo de 50%) para sensibilidades, log-normal para os desvios (como no ADR 0033).
- **Fixos:** estados estacionários (crescimento, prêmio, dívida, primário, EUA), pesos do IPCA, regra fiscal, persistência da meta percebida, câmbio fora da IS (`b4`), peso da meta do CMN (ADR 0045) e **a regra de Taylor** (`g1`, `g2`, `g3`), escolha do coordenador (ver Resultado).
- **Janela reservada:** a avaliação usa parâmetros estimados com dados até 2022T4 e erros nas origens 2022T4–2025T3, nunca vistas pela estimação, com o teste de Diebold-Mariano (correção HLN).
- **Em produção, a estimação com a amostra inteira** (2004T1–2026T3). Os parâmetros mudam pouco entre as duas amostras.

## Resultado

Verossimilhança (amostra inteira): −1.718,1 com a calibração anterior; −1.579,4 com a estimação (Taylor calibrada); −1.565,9 estimando também a Taylor.

Parâmetros (Taylor calibrada):

| | Antes | Até 2022T4 | Amostra inteira |
|---|---|---|---|
| b1 persistência do hiato | 0,70 | — | 0,745 |
| b2 juro real na IS | 0,15 | — | 0,088 |
| b3 hiato dos EUA | 0,05 | — | 0,216 |
| a1 inércia (12 meses) | 0,75 | — | 0,802 |
| a2 custos marginais | 0,10 | — | 0,149 |
| a3 peso do hiato (resto: câmbio) | 0,75 | — | 0,494 |
| a4 segunda ordem do choque de oferta | 0,25 | — | 0,041 |
| ρn persistência do não-núcleo | 0,60 | — | 0,193 |
| e1 componente adaptativo do câmbio | 0,40 | — | 0,242 |
| c_cred credibilidade | 0,02 | — | 0,008 |
| ρe12 cunha do Focus | 0,50 | — | 0,641 |
| ρprem, ρspr, c_spr, ρg, b5, b6 | 0,95; 0,85; 0,30; 0,90; 0,10; 0,10 | — | 0,970; 0,732; 0,336; 0,940; 0,081; 0,094 |

Os valores até 2022T4 ficam perto desses (por exemplo, a4 0,04, ρn 0,20, a3 0,52, e1 0,23). A inovação da cunha do Focus cai de 1,34 para 0,47 p.p.: com a Phillips reestimada, a expectativa do modelo fica bem mais perto da do mercado.

Janela reservada (estimado até 2022T4; 12 origens, 2022T4–2025T3; borda típica; RMSE em p.p.):

| | IPCA 4 tri, h = 2 / 4 / 8 | Selic, h = 4 / 8 | PIB 4 tri, h = 2 / 4 / 8 |
|---|---|---|---|
| Calibração anterior | 0,44 / 1,12 / 1,08 | 1,20 / 3,37 | 0,69 / 1,04 / 0,97 |
| **Estimado, Taylor calibrada** | **0,38 / 0,96 / 1,07** | **1,30 / 3,80** | **0,65 / 0,93 / 0,89** |
| Estimado, Taylor estimada (g2 = 3,2) | 0,38 / 0,96 / 1,28 | 1,33 / 4,02 | 0,65 / 0,75 / 0,75 |
| AR(1) da inflação trimestral | 0,78 / 1,13 / 0,98 | — | — |
| Focus 12 meses | — / 1,10 / — | — | — |
| Passeio aleatório da Selic | — | 2,65 / 2,69 | — |

- Nenhuma diferença contra a calibração é significativa com 12 origens; para h = 2 e 4 no IPCA, o Diebold-Mariano dá −1,84 (p = 0,09) e −0,93 (p = 0,37).
- A comparação favorece a calibração anterior, que foi escolhida olhando erros até 2024T4.
- Todos os modelos erram a Selic para baixo em 2023–2026 (viés de −2,7 a −3,5 p.p. em 8 trimestres): a Selic foi a 15%. É problema do juro neutro e do prêmio, não da estimação.
- Com a Taylor estimada, a reação à inflação sobe para 3,2 e a Selic em 8 trimestres piora. Por isso a regra ficou calibrada.

Na base de 16/12/2026, com a borda irregular:

| | Antes | Agora |
|---|---|---|
| IPCA 2027 / 2028 / 2029 | 4,14 / 3,79 / 3,61 | 4,52 / 3,93 / 3,62 |
| Selic fim de 2027 / 2028 / 2029 | 12,50 / 11,73 / 11,37 | 13,04 / 12,07 / 11,37 |
| PIB 2027 / 2028 (4º tri contra 4º tri) | 2,15 / 2,43 | 1,80 / 1,94 |
| Hiato 3T26 / 2027 | −0,73 / −0,97 | +0,41 / −0,12 |

O hiato muda de sinal no 3T26: com a IS e a Phillips reestimadas e o Focus 12 meses com mais peso no filtro, a inflação alta e as expectativas altas são lidas como economia ainda aquecida. O IPCA de 2027 fica mais perto do Focus (5,3%).

## Alternativas

- **Manter a calibração:** verossimilhança muito pior, parâmetros escolhidos um a um e já desatualizados; a janela de teste não estava mais fora da amostra.
- **Estimar também a regra de Taylor:** melhor verossimilhança e PIB, mas a Selic e o IPCA em 8 trimestres pioram na janela reservada.
- **Estimação recursiva (reestimar a cada origem):** a avaliação mais limpa, mas cara (cerca de 80 s por estimação) e, com só 12 origens, não mudaria a conclusão. Fica para quando a janela reservada crescer.
- **Prioris mais frouxas:** deixariam os parâmetros mal identificados (prêmio, crédito) andarem com o ruído.

## Consequências

- **Calibração:** 17 parâmetros e 20 desvios novos em `qpm/modelo.py`, cada um com "estimado na 1.18.0, ADR 0046 (antes: …)".
- **Revisar a estimação:** rodar `python -m analises.estimacao_conjunta --ate <trimestre> --fixar g1 g2 g3 --saida <arquivo>` e avaliar com `python -m analises.teste_estimacao --estimado <arquivo>`. As decisões de calibração passam a sair dessa dupla, e não mais de testes de um parâmetro de cada vez na janela de 2012–2024.
- **Janela reservada:** a de 2023–2026 já foi usada uma vez. Na próxima revisão, ela deve andar para frente.
- **ADRs "a revisar" de calibração** (0010, 0013 e seguintes): ficam substituídos por este nos valores; as escolhas de estrutura (câmbio fora da IS, núcleo × não-núcleo etc.) seguem valendo.
- **Vintage:** o código do modelo muda, e a primeira rodada depois do merge grava uma vintage nova.

# ADR 0084 — Potencial e hiato pela função de produção

- **Status:** Aceita (implementada na 1.40.0)
- **Data da decisão:** 2027-01-01
- **Origem:** investigação do PIB de 2028 da casa; decisão do Gabriel de adotar um hiato com função de produção
- **Substitui:** [ADR 0012](0012-filtro-univariado.md); em parte, [ADR 0054](0054-blocos-centrais-da-fase-5.md) (mercado de trabalho no filtro), [ADR 0011](0011-potencial-flexivel.md) (processo do potencial) e [ADR 0046](0046-estimacao-conjunta.md) (valores estimados e amostra)

## Contexto

O hiato saía só do PIB e da inflação, com o potencial em passeio aleatório. Ele era revisto em 1,73 p.p. (RMS) entre a hora e a amostra toda e não dizia de onde vinha. Dois testes de 1º/1/2027 mostraram o problema:

- **O peso do hiato dos EUA na IS (`b3` = 0,216) vinha da pandemia.** Sem 2020T1–2021T2, a estimativa é de 0,072; até 2018, de 0,068. Mas, só com essa correção, o hiato de hoje passa de +0,4% para −0,6%, com o desemprego em 5,3%.
- **Só pôr o desemprego no filtro não resolve.** Toda queda do desemprego vira aquecimento, porque nada no modelo liga o desemprego neutro ao potencial. O erro do PIB em 4 trimestres sobe de 0,93 para 1,69 p.p. em 2022–25.

## Decisão

- **O potencial sai dos fatores, dentro do filtro**, com participação do capital \(\alpha = 0{,}4\):

$$
\Delta\bar y_t = g^A_t + \alpha\,\Delta k_t + (1-\alpha)\,\Delta\bar\ell_t, \qquad
\bar y_t = \bar y_{t-1} + \tfrac14\Delta\bar y_t - (1-\alpha)\,\lambda\,(\bar u_t - \bar u_{t-1}) + \varepsilon^{\bar y}_t
$$

- **Quatro observáveis novas:** desocupação, utilização da capacidade, crescimento do capital (Ipea, prolongado pela FBCF) e força de trabalho (ocupados da PNAD sobre \(1-u\), desde 2012).
- **Crescimento de longo prazo inalterado** (`g_ss` = 2%): a força de trabalho converge a 0,5% ao ano (calibrado), e a produtividade completa a conta.
- **Estimação sem a pandemia:** produto, hiato dos EUA e fatores em branco de 2020T1 a 2021T2. A regra de Taylor segue calibrada. No filtro, os dados da pandemia ficam: o hiato de hoje muda 0,03 p.p.
- **Tunes:** `DLA_GDP_BAR` segue tunável, agora pelo choque de produtividade.

## Resultados

RMSE em p.p. (viés entre parênteses), com a borda típica. "Até a 1.39.0" é a especificação anterior reestimada com a pandemia, quase idêntica à que estava em uso.

| | Até a 1.39.0 | Função de produção |
|---|---|---|
| Revisão do hiato na ponta (RMS) | 1,73 | **0,53** |
| Correlação do hiato na hora com o final | 0,58 | **0,98** |
| PIB, 4 tri, desde 2012 | 3,13 (+0,97) | **2,60** (+0,68); p = 0,30 |
| PIB, 4 tri, 2022T4–2025T3 | **0,93** (−0,75) | 1,36 (−1,19); p = 0,17 |
| PIB, 8 tri, 2022T4–2025T3 | **0,90** (−0,52) | 1,43 (−1,18) |
| Selic, 8 tri, 2022T4–2025T3 | 3,80 (−3,35) | **3,42** (−2,96) |
| IPCA, 4 tri, 2022T4–2025T3 | 0,91 (−0,19) | 0,91 (−0,20) |

O hiato do 2026T3 passa de +0,4% para +1,5%, com desemprego neutro de 6,6% e crescimento potencial de 1,7%.

## Alternativas consideradas

- **Medida pronta do satélite de hiato ([ADR 0069](0069-funcao-de-producao-no-hiato.md)) como observável:** usa tendências HP, que mudam na ponta. Revisão de 2,11 p.p. e PIB pior nas duas janelas (3,47 e 1,82).
- **Função de produção sem a utilização da capacidade:** revisão de 0,96 p.p. e erro do PIB de 1,77 em 2022–25.
- **Só reestimar sem a pandemia, sem fatores:** menor erro do PIB em 2022–25 (0,68) e empate desde 2012 (2,60), mas hiato negativo hoje e correlação de 0,38 entre a hora e o final.

Os scripts das alternativas estão no branch `lab/hiato-eua-b3`; a comparação com a especificação anterior, em `analises/teste_funcao_producao.py`.

## Consequências

- **O PIB projetado cai.** O hiato positivo precisa se fechar. Nos anos de 2022 a 2025, essa leitura teria projetado 1,2 p.p. de PIB a menos do que ocorreu, em média. É o preço da troca, e nenhuma das diferenças do PIB é estatisticamente significativa.
- **O desemprego neutro passa a ser a premissa central.** Ele é estimado perto de 6,6% e quase não caiu desde 2022, enquanto o desemprego foi de 8,4% a 5,3%. Se a queda for estrutural, o hiato está superestimado.
- **Hiato antes de 2012 menos informado:** não há força de trabalho nacional antes da PNAD Contínua.
- A capacidade só entra com o trimestre fechado.
- O satélite de hiato troca o "QPM multivariado" pelo "QPM sem os fatores".

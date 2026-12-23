# ADR 0065 — r − g estimado: testado e mantido calibrado

- **Status:** Aceita (1.28.0)
- **Data da decisão:** 2026-12-23
- **Origem:** Fase 7C do roadmap, item 7.11; responde ao ponto deixado pelo [ADR 0054](0054-blocos-centrais-da-fase-5.md)

## Contexto

O primário de equilíbrio de 3,6% do PIB vem do r − g de longo prazo do modelo: juro neutro de 6,5% e crescimento de 2,0%, os dois calibrados. O item 7.11 pedia estimar o prêmio (`prem_ss`), o crescimento potencial de longo prazo (`g_ss`) e a reação do primário à dívida (`f_div`) juntos, com a dívida observada.

O teste (`analises.teste_nucleo_7c`) estima os três na estimação conjunta do [ADR 0046](0046-estimacao-conjunta.md), com o primário de equilíbrio derivado deles. As prioris voltam à calibração anterior à 1.18.0, para não contar os dados duas vezes. Testa também `aj_div`, o ajuste médio da dívida: o que a conta de r − g com a Selic não explica em média (taxa implícita abaixo da Selic, deflator diferente do IPCA, ajustes patrimoniais).

A avaliação é recursiva: reestimação a cada dois anos, de 2012T4 a 2024T4, e cada origem usa só parâmetros estimados até ela. Origens de 2012T4 a 2025T3, sem 2020T1–2021T2, com os dados finais (não os de tempo real).

## Resultado

| Amostra inteira | Calibrado | r − g | r − g e ajuste | Só ajuste |
|---|---|---|---|---|
| `prem_ss` (p.p.) | 5,75 | 4,58 | 4,65 | 5,75 |
| `g_ss` (% a.a.) | 2,00 | 1,87 | 1,86 | 2,00 |
| `f_div` | 0,030 | 0,034 | 0,034 | 0,030 |
| `aj_div` (% do PIB por ano) | 0 | 0 | −0,56 | −0,60 |
| Primário de equilíbrio (% do PIB) | 3,60 | 2,77 | 2,27 | 3,00 |
| Log-verossimilhança | −1933,8 | −1933,1 | −1932,7 | −1933,3 |

Os dados informam pouco: a verossimilhança sobe 0,7 com três parâmetros. Na versão com todos os parâmetros livres, inclusive a regra de Taylor, o desvio a posteriori é de 0,78 no prêmio (priori de 1,0), 0,46 no crescimento (priori de 0,5) e 0,62 no ajuste da dívida; `f_div` fica na priori.

Erro quadrático médio (p.p.), contra a mesma especificação com r − g calibrado:

| Origens 2012T4–2025T3 | Calibrado | r − g | r − g e ajuste | Só ajuste |
|---|---|---|---|---|
| Selic 4 / 8 trimestres | 1,11 / 2,89 | 1,20 / 3,17 | 1,20 / 3,17 | 1,11 / 2,90 |
| Primário 4 / 8 trimestres | 1,33 / 2,25 | 1,27 / 2,04 | 1,27 / 2,05 | 1,33 / 2,23 |
| Dívida 4 / 8 trimestres | 3,13 / 5,83 | 3,22 / 6,35 | 3,11 / 6,08 | 3,08 / 5,82 |
| PIB 4 / 8 trimestres | 2,99 / 3,06 | 3,01 / 3,26 | 3,02 / 3,26 | 2,99 / 3,06 |
| IPCA 4 / 8 trimestres | 1,37 / 2,55 | 1,38 / 2,61 | 1,38 / 2,61 | 1,37 / 2,55 |

O r − g menor melhora o primário (p de 0,03 em 8 trimestres), mas aumenta o viés da Selic em 8 trimestres, de −0,16 para −0,76 p.p.; nas origens desde 2022T4, de −3,35 para −3,84. O modelo projeta a Selic abaixo do que ocorreu, e um neutro mais baixo piora isso: o viés recente não vem de um r − g alto, como se supunha. O ajuste da dívida sozinho melhora a dívida nas origens desde 2022T4 (4,18 para 3,64 em 8 trimestres, com 8 origens), mas não na amostra longa.

Em todas as versões a dívida converge a 80% do PIB no longo prazo, mas muito devagar: sem tunes, ainda passa de 100% em dez anos.

## Decisão

`prem_ss`, `g_ss`, `f_div` e `prim_ss` ficam como estão, e `aj_div` não entra no modelo. Decisão do Gabriel, com as três opções lado a lado.

## Alternativas consideradas

- **Só o ajuste da dívida:** é a opção com melhor argumento econômico e não piora IPCA, Selic nem PIB. Ficou de fora porque a estimativa (−0,6 ± 0,6) não se distingue de zero e o ganho só aparece em poucas origens recentes.
- **r − g estimado:** troca um primário melhor por uma Selic pior, com parâmetros que os dados quase não identificam.

## Consequências

- A base continua a embutir um ajuste fiscal até 3,6% do PIB. O primário dos próximos trimestres segue como julgamento, com os tunes de `PRIM_T` do satélite fiscal.
- Vale repetir o teste quando houver mais trimestres com dívida e juros altos, ou uma medida pública da taxa implícita da dívida bruta que entre como observável.
- O modelo e a base não mudam. O termo `aj_div` existe só em `analises/teste_nucleo_7c.py`.

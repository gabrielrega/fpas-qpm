# ADR 0054 — Blocos centrais da Fase 5: testados e mantidos de fora

- **Status:** Aceita (registrada na 1.24.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 5 do roadmap e pontos em aberto do [ADR 0047](0047-fechamento-da-revisao.md): mercado de trabalho no filtro, primário de equilíbrio, juro neutro e prêmio, expectativa de mercado no juro real

## Contexto

Quatro mudanças no núcleo esperavam teste:

1. **Mercado de trabalho no filtro:** desemprego e NUCI observados (`OBSERVAVEIS_MV`). O [ADR 0012](0012-filtro-univariado.md) os deixou de fora por piorarem o PIB.
2. **Primário de equilíbrio:** `prim_ss` = 3,6% do PIB, o que estabiliza a dívida em 80% com o juro neutro do modelo. A base embute um ajuste fiscal que ninguém projeta.
3. **Viés da Selic:** a Selic projetada ficou abaixo da realizada em 2023–26, em −3,1 p.p. em 8 trimestres na janela 2022T4–2025T3.
4. **Expectativa de mercado no juro real:** a opção B do [ADR 0044](0044-cunha-do-focus-persistente.md), `RR = RS − E12`.

## Decisão

- **Uma bateria só** (`analises/teste_fase5.py`): pseudo-OOS com a borda típica, nas origens 2012T4–2025T3, sem alvos em 2020–21. Avalia IPCA e PIB em 4 trimestres, a Selic e o primário em 12 meses, a 1, 4 e 8 trimestres, com Diebold-Mariano contra o modelo em uso. Parâmetros e desvios são os da amostra toda, porque a janela reservada de 2022–25 já foi usada (ADR 0047).
- **Nenhuma das quatro mudanças entra no modelo.** O núcleo fica como está.

| Variante | IPCA h=8 | Selic h=8 (viés) | PIB h=4 | Primário h=8 |
|---|---|---|---|---|
| Em uso | 2,49 | 2,93 (−0,43) | 3,12 | 2,24 |
| Trabalho no filtro | 2,50 | 3,02 (−0,41) | 3,87 (p = 0,18) | 2,25 |
| `prim_ss` = 1,5 (meta da LDO para 2030) | 2,50 | 2,95 (−0,56) | 3,11 | 1,99 (p = 0,03) |
| `prim_ss` = 0 | 2,51 | 2,97 (−0,65) | 3,11 | 1,84 (p = 0,05) |
| `rho_prim` = 0,99 | 2,49 | 2,93 (−0,40) | 3,12 | 2,12 |
| `prem_ss` = 7,25, `prim_ss` coerente | 2,46 | 2,90 (+0,08) | 3,15 | 2,41 (p = 0,01) |
| `RR = RS − E12` | 2,49 | 2,93 (−0,42) | 3,08 (p = 0,12) | 2,24 |

RMSE em p.p. (primário em % do PIB); p de Diebold-Mariano contra o modelo em uso, quando abaixo de 0,20.

## Alternativas consideradas (e por que nenhuma entra)

- **Trabalho no filtro:** o PIB piora em 1 e 4 trimestres (a 1 trimestre, p = 0,01). No satélite de hiato ([ADR 0051](0051-satelite-de-hiato.md)), o multivariado revisa tanto quanto o univariado e não prevê melhor o núcleo. Confirma o ADR 0012.
- **Primário de equilíbrio mais baixo:** prevê melhor o primário em 8 trimestres. O custo está no longo prazo. Com o juro neutro do modelo (r − g de 4,5 p.p.), um primário de 1,5% não estabiliza a dívida, e a reação do primário à dívida (`f_div` = 0,03) é quase igual ao efeito da dívida sobre o prêmio (`f_prem`). A dívida da base passa de 110% para 124% em 10 anos e não para de subir no horizonte de 50 anos. O estado estacionário perde o sentido. Primário mais persistente (`rho_prim` = 0,99) melhora pouco e também põe a dívida acima de 120% em 10 anos.
- **A coerência fica no modelo, e a realidade no tune.** O primário da base segue convergindo ao que estabiliza a dívida. A casa ajusta o primário com as sugestões de `PRIM_T` do satélite fiscal, como desde a 1.10.0. O problema de fundo é o r − g alto do modelo. A LDO estabiliza a dívida perto de 87% com primário de 1,3% porque supõe r − g bem menor.
- **Viés da Selic:** um prêmio mais alto zera o viés na janela longa e só reduz o de 2023–26 de −3,1 para −2,6 p.p. Em troca, piora o PIB e o primário. O viés de 2023–26 vem da reação do BC naquele ciclo (expectativas desancoradas e prêmio fiscal), não do nível do juro neutro. Fica para os tunes de `RR_BAR` e `RS`, com o satélite Copom e o satélite de câmbio (risco doméstico).
- **Expectativa de mercado no juro real:** quase nada muda. A cunha persistente já leva o Focus para o filtro. A opção B fica de fora, por simplicidade.

## Consequências

- O modelo não muda: sem vintage nova por esta decisão.
- `analises/teste_fase5.py` fica como bateria para as próximas variantes do núcleo.
- Os pontos em aberto do ADR 0047 sobre primário, juro neutro e opção B saem do roadmap como testados. A revisão do r − g do modelo, com a estimação do prêmio e do crescimento potencial de longo prazo, entra como item novo.

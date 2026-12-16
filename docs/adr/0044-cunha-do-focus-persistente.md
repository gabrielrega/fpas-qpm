# ADR 0044 — Cunha do Focus 12 meses persistente

- **Status:** Proposta · em laboratório (`lab/cunha-focus`)
- **Data da decisão:** 2026-12-16
- **Origem:** revisão geral de 16/12/2026 (item 5, opção A); `analises/teste_cunha.py`; muda a cunha do [ADR 0034](0034-bloco-fiscal-e-credibilidade.md)

## Contexto

Desde a 1.10.0, o Focus 12 meses entra no filtro como a expectativa do modelo para o IPCA dos próximos 12 meses mais uma cunha ([ADR 0034](0034-bloco-fiscal-e-credibilidade.md)). A cunha era ruído sem memória. Isso tinha dois problemas:

- **Salto na projeção.** Com a cunha sem memória, a projeção a zera no trimestre seguinte. Na vintage de 16/12/2026, o Focus observado no 4T26 era 5,1%, e o projetado para o 1T27 caía para 4,3%, só porque a cunha sumia.
- **Filtro mal especificado.** O mercado costuma ficar acima ou abaixo do modelo por vários trimestres seguidos. Uma cunha sem memória não representa isso: o filtro trata a distância persistente como ruído grande (desvio estimado de 1,52 p.p.).

## Decisão

- A cunha vira um processo AR(1): `E12 = D4L_CPI{+4} + W_E12` e `W_E12 = rho_e12·W_E12{-1} + SHK_E12`.
- **A cunha só descreve o Focus.** Não entra no juro real ex ante nem na meta percebida, que continuam com a expectativa do modelo ([ADR 0005](0005-juro-real-ex-ante-12-meses.md)). Fazer a expectativa de mercado pesar na economia (opção B da revisão) fica para quando a reação do BC à âncora for revista.
- `rho_e12` = 0,5, o máximo do perfil da verossimilhança, com os desvios de todos os choques reestimados a cada valor pelo método do [ADR 0033](0033-desvios-dos-choques-estimados.md). O desvio da inovação passa de 1,52 para 1,34 p.p.; os demais desvios ficam como estavam (mudaram pouco no perfil: até 0,05 p.p., fora as tendências do câmbio real, sempre mal identificadas).

## Resultado

Perfil da verossimilhança (vintage de 16/12/2026):

| ρ | 0 | 0,3 | 0,5 | 0,6 | 0,7 | 0,8 | 0,9 | 0,95 |
|---|---|---|---|---|---|---|---|---|
| Log-verossimilhança | −1.826,5 | −1.817,3 | **−1.815,6** | −1.816,4 | −1.818,2 | −1.820,9 | −1.824,4 | −1.826,3 |
| Desvio da inovação (p.p.) | 1,52 | 1,37 | 1,34 | 1,34 | 1,37 | 1,41 | 1,46 | 1,49 |

O ganho de 10,9 na log-verossimilhança com um parâmetro a mais é grande (razão de verossimilhança de 21,8).

Pseudo-OOS com dados finais, origens 2012T4–2024T4, alvos sem 2020T1–2021T2 (RMSE em p.p.; "típica" é a borda irregular da situação mais comum, [ADR 0043](0043-borda-irregular.md)):

| | h = 1 | h = 2 | h = 4 | h = 8 |
|---|---|---|---|---|
| Focus 12 meses projetado, ρ = 0, sem borda | 1,82 | 1,70 | 1,27 | 1,27 |
| Focus 12 meses projetado, ρ = 0,5, sem borda | 0,85 | 1,22 | 1,16 | 1,26 |
| IPCA 4 tri, ρ = 0 / 0,5, sem borda | 0,89 / 0,89 | 1,57 / 1,58 | 2,68 / 2,68 | 3,44 / 3,44 |
| IPCA 4 tri, ρ = 0 / 0,5, borda típica | 0 / 0 | 0,80 / 0,80 | 1,93 / 1,93 | 3,16 / 3,28 |
| Selic, ρ = 0 / 0,5, borda típica | 0 / 0 | 0 / 0 | 1,35 / 1,31 | 3,37 / 3,31 |
| PIB 4 tri, ρ = 0 / 0,5, borda típica | 0,94 / 0,94 | 1,69 / 1,69 | 3,00 / 3,00 | 2,88 / 2,91 |

O ganho está na trajetória do Focus projetado. IPCA, Selic e PIB ficam praticamente iguais: com a inovação ainda grande (1,34 p.p.), o filtro continua dando pouco peso ao Focus. O tamanho dessa inovação diz que a expectativa do modelo e a do mercado se movem de formas diferentes; é um sinal para a revisão da formação de expectativas, não algo que a cunha resolva.

Na vintage de 16/12/2026, com a borda: Focus 12 meses projetado de 5,1% no 4T26 para 4,6% no 1T27 e 4,4% no 2T27 (antes: 4,3% e 4,2%); IPCA de 2027 de 4,4% para 4,3%, porque parte do Focus alto passa a ser lida como distância persistente do mercado; Selic do fim de 2027 praticamente igual (12,63% para 12,58%).

## Alternativas

- **Ficar como estava** (ρ = 0): verossimilhança pior e o salto no Focus projetado.
- **ρ alto fixado à mão** (0,8 ou 0,9): a verossimilhança cai; o Focus projetado ficaria colado demais ao observado.
- **Focus 12 meses como erro de medida, sem cunha:** obrigaria o modelo a reproduzir o Focus no filtro e jogaria a distância entre os dois nos choques estruturais.
- **Opção B, cunha na economia** (juro real ou credibilidade pela expectativa de mercado): muda o canal de política monetária e depende da revisão da reação do BC à âncora (item 4); fica para depois.

## Consequências

- Variável nova `W_E12` (cunha, p.p.) no modelo e no painel; parâmetro novo `rho_e12`. O choque `SHK_E12` passa a ser a inovação da cunha, ainda no grupo "Expectativas de mercado" da decomposição.
- Com o Focus acima do modelo, parte dele é lida como distância persistente, que não move a inflação do modelo. Nos dados de hoje, a base de IPCA fica um pouco mais baixa.
- A vintage muda (o código do modelo entra na assinatura); a primeira rodada depois do merge grava uma vintage nova.
- Tunes do Focus 12 meses não existem; a cunha não é tunável.

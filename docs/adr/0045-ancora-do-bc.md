# ADR 0045 — Âncora do BC: meta efetiva entre a percebida e a do CMN

- **Status:** Proposta · em laboratório (`lab/ancora-bc`)
- **Data da decisão:** 2026-12-16
- **Origem:** revisão geral de 16/12/2026 (item 4); `analises/teste_ancora.py`; muda a regra de Taylor do [ADR 0006](0006-meta-percebida.md)

## Contexto

Desde a 0.3.0, o BC do modelo reage ao núcleo esperado contra a meta percebida, o Focus de 3 anos à frente ([ADR 0006](0006-meta-percebida.md)). Desde a 1.10.0, a meta percebida sobe com a inflação acima dela (credibilidade endógena, [ADR 0034](0034-bloco-fiscal-e-credibilidade.md)). As duas decisões juntas fazem o BC do modelo acomodar a desancoragem: se o mercado passa a esperar 4%, o BC persegue 4% e a inflação converge para 4%, não para a meta do CMN. O BCB real tem mandato de 3% e, quando as expectativas se desancoram, aperta mais por causa disso.

A diferença pouco importava enquanto o Focus de 3 anos ficava perto da meta. Em dezembro de 2026, a meta percebida está em 3,8–4,0% (média do trimestre e últimas leituras), contra meta de 3%.

A meta percebida também voltava, devagar, a 3% fixos (`pi_ss`), mesmo em 2005–2018, quando a meta do CMN era 4,5%.

## Decisão

- **Meta do CMN no modelo.** Nova variável `D4L_CPI_META` (meta do CMN do ano, % a.a. contínua), observável, em passeio aleatório com choque calibrado de 0,10 p.p. (fora da estimação, [ADR 0033](0033-desvios-dos-choques-estimados.md)). Na projeção fica onde está; é tunável, para cenários de mudança da meta. Sai o parâmetro `pi_ss`.
- **A meta percebida volta à meta do CMN do momento**, não a 3% fixos. Com \(\rho_{tar} = 0{,}995\), a diferença no histórico é pequena.
- **Meta efetiva do BC.** A regra de Taylor reage ao núcleo esperado contra \((1-k_{meta})\cdot\) meta percebida \(+\, k_{meta}\cdot\) meta do CMN, com **\(k_{meta} = 0{,}5\)**, escolha do coordenador em 16/12/2026 entre 0 (como estava), 0,5 e 1.

## Resultado

Os dados passados não escolhem \(k_{meta}\) (vintage `2026-12-16-4`; pseudo-OOS com dados finais, origens 2012T4–2024T4, alvos sem 2020T1–2021T2, borda irregular típica):

| | k = 0 | k = 0,5 | k = 1 |
|---|---|---|---|
| Log-verossimilhança (`prem_ss` = 5,75) | −1.719,2 | −1.718,0 | −1.717,9 |
| IPCA 4 tri, RMSE em 4 / 8 tri (p.p.) | 1,93 / 3,27 | 1,94 / 3,25 | 1,95 / 3,24 |
| Selic, RMSE em 4 / 8 tri | 1,31 / 3,31 | 1,31 / 3,33 | 1,31 / 3,35 |
| PIB 4 tri, RMSE em 4 / 8 tri | 3,00 / 2,91 | 3,04 / 2,94 | 3,08 / 2,97 |

A razão: no passado, o Focus de 3 anos ficou quase sempre perto da meta, e as duas âncoras davam o mesmo. A escolha é sobre como representar o BC agora, com as duas distantes, e não algo que a amostra resolva.

Também testei o prêmio de longo prazo (`prem_ss`, que fixa o juro neutro) em 4,25, 4,75, 5,25, 5,75 e 6,25. A verossimilhança prefere levemente os valores baixos (diferença de até 1,3), mas o viés da Selic em 8 trimestres piora (de −0,88 para −1,26 p.p. com 4,75). `prem_ss` fica em 5,75.

Na base de 16/12/2026 (com a borda irregular):

| | k = 0 | **k = 0,5** | k = 1 |
|---|---|---|---|
| IPCA 2027 / 2028 / 2030 | 4,31 / 4,11 / 3,96 | **4,14 / 3,79 / 3,51** | 3,98 / 3,52 / 3,15 |
| Selic fim de 2027 / 2028 / 2030 | 12,58 / 12,00 / 11,73 | **12,50 / 11,73 / 11,24** | 12,44 / 11,53 / 10,86 |
| Hiato em 2027 (%) | −0,80 | **−0,97** | −1,14 |
| Meta percebida em 2030 | 3,84 | **3,77** | 3,70 |

Com o BC apertando mais contra a desancoragem, o hiato fica mais negativo e a inflação cai mais; como a inflação esperada cai, a Selic nominal termina mais baixa, embora o juro real fique mais alto. A meta percebida segue acima da do CMN por anos: o mercado do modelo demora a acreditar.

## Alternativas

- **Manter a meta percebida (k = 0):** o BC do modelo acomoda a desancoragem; com a meta percebida em 4%, a inflação converge para 4%.
- **Só a meta do CMN (k = 1):** o BC com credibilidade total; o modelo vai a 3% enquanto o mercado espera 4% por anos, a mesma distância que motivou o [ADR 0006](0006-meta-percebida.md).
- **Estimar \(k_{meta}\):** a verossimilhança é plana; o número sairia do ruído.
- **Termo de reação à desancoragem com outro coeficiente** (\(g_2(\pi - \pi^{tar}) + g_4(\pi^{tar} - \pi^{cmn})\)): equivale a \(k_{meta} = g_4/g_2\); a mistura é mais fácil de ler.
- **Meta do CMN constante em 3%** (sem a variável nova): erraria a âncora do histórico de 2005–2018 (4,5%).

## Consequências

- Variável, observável, choque e tune novos (`D4L_CPI_META`, `SHK_D4L_CPI_META`, grupo "Meta do CMN" na decomposição); parâmetro novo `k_meta`; sai `pi_ss`. A base (`base.csv`) ganha a coluna `D4L_CPI_META`; `analises.teste_curva_is.ler_base` a refaz de `META_CMN` em vintages antigas.
- Na borda irregular, a meta do CMN entra sempre: é conhecida de antemão.
- A base de IPCA fica mais baixa e a de Selic também, com hiato mais negativo; a distância para o Focus (5,3% em 2027) aumenta.
- A opção B da cunha do Focus ([ADR 0044](0044-cunha-do-focus-persistente.md)), expectativa de mercado no juro real ou na credibilidade, pode ser revista sobre esta âncora.
- O código do modelo muda: a primeira rodada depois do merge grava uma vintage nova.

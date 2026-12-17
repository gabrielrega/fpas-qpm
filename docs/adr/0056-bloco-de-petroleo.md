# ADR 0056 — Bloco de petróleo no QPM

- **Status:** Aceita (implementada na 1.25.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 6 do roadmap (bloco central "Energia")

## Contexto

O choque de petróleo só entrava na projeção por tune no não-núcleo (`DLA_CPIN`), sem uma ligação explícita com o Brent e o câmbio. A Fase 6 pedia o caminho Brent → combustíveis domésticos → administrados no núcleo do modelo. Na regressão do não-núcleo trimestral agregado, o petróleo não aparece (coeficiente com sinal errado e não significativo). A alimentação domina a variância. Item a item, o repasse aparece com clareza.

## Decisão

- **Brent no modelo:** `L_POIL` (100·log do Brent em US$), observável e tunável em US$/barril, como o câmbio. A variação real (descontado o CPI dos EUA) segue um AR(1), `DLA_POIL_R = rho_oil·DLA_POIL_R{-1} + SHK_DLA_POIL`, e a variação nominal é `DLA_POIL = DLA_CPI_RW + DLA_POIL_R`.
- **Canal para a inflação:** `a_oil·(DLA_POIL_R + 4·ΔL_Z)` no não-núcleo, ou seja, a variação real do Brent em reais. No estado estacionário, o termo se anula.
- **Calibração por item** (`analises/teste_energia.py`):
    - repasse acumulado em 0–3 meses por 1% de Brent em reais, no regime de preços atual da Petrobras (desde maio de 2023): gasolina 0,145, diesel 0,449 e gás de botijão 0,069;
    - pesos médios no IPCA nos últimos 12 meses: 5,17%, 0,25% e 1,24%;
    - `a_oil` = Σ peso × repasse ÷ (1 − `w_x`) = 0,023;
    - `rho_oil` = 0,17 e desvio de 63 p.p., pelo AR(1) trimestral do Brent real desde 2004. O desvio fica fixo na estimação dos demais choques.
- **Dados:** Brent spot diário da EIA (série RBRTE), média do trimestre, na base da rodada (`BRENT` e `L_POIL`).
- **Premissa:** o satélite de petróleo sugere o Brent de cada trimestre pelo STEO da EIA ([ADR 0057](0057-satelites-de-energia.md)).

## Alternativas consideradas

- **Estimar `a_oil` no não-núcleo agregado:** sai negativo e não significativo, porque a alimentação e a política tarifária afogam o sinal.
- **Repasse dos regimes anteriores:** no regime de paridade de importação (2016–2023), o repasse da gasolina era de 0,306, o dobro do atual. Na fase de controle de preços (2012–2016), era nulo. O regime atual é o que vale para a projeção. Uma mudança de política da Petrobras pede recalibrar.
- **Termos de troca no câmbio de equilíbrio:** o BEER do satélite de câmbio já mostrou termos de troca sem significância ([ADR 0048](0048-opcoes-de-projecao-do-cambio.md)). Ficaram de fora.
- **Brent em reais pelo câmbio nominal:** traria a identidade do câmbio nominal para dentro da dinâmica. O câmbio real dá o mesmo efeito sem tocar o nominal.

## Consequências

- **Pseudo-OOS** (2012T4–2025T3, `analises.teste_fase5`):
    - o IPCA em 4 trimestres melhora de 1,41 para 1,38 p.p. de RMSE (p = 0,07);
    - o IPCA em 8 trimestres, a Selic e o PIB ficam praticamente iguais.
- **Efeito de um choque de petróleo:** um choque de 30% no Brent em um trimestre sobe o IPCA em 12 meses em cerca de 0,25 p.p., o tamanho que os repasses item a item indicam.
- **Mudança de modelo:**
    - vintage nova;
    - os tunes de `DLA_CPIN` por causa do petróleo passam a ser tunes do Brent;
    - grupo novo de choques na decomposição ("Petróleo").
- **Interface:** o tune do Brent é em US$/barril, convertido para 100·log, como o câmbio. `NIVEIS_LOG` no estado diz ao painel quais níveis mostrar assim.

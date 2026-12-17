# ADR 0057 — Satélites de petróleo, combustíveis e eletricidade

- **Status:** Aceita (implementada na 1.25.0)
- **Data da decisão:** 2026-12-17
- **Origem:** Fase 6 do roadmap (satélites "Petróleo", "Combustíveis no Brasil" e "Eletricidade e hidrologia")

## Contexto

O bloco de petróleo do QPM ([ADR 0056](0056-bloco-de-petroleo.md)) precisa de uma trajetória para o Brent. O analista também precisa de leituras de curto prazo dos preços domésticos de energia.

## Decisão

- **Petróleo** (`satelites/petroleo`):
    - premissa do STEO da EIA (Brent spot, mês a mês até o fim do ano seguinte), em médias trimestrais;
    - no trimestre corrente, a média diária observada mais o STEO dos meses que faltam;
    - cenários alto e baixo pela volatilidade trimestral do Brent desde 2004 (faixa de 90%, σ de 16,4% por trimestre);
    - sugere `L_POIL` em cada trimestre, com a faixa;
    - status de premissa.
- **Combustíveis** (`satelites/combustiveis`):
    - para gasolina, diesel e gás de botijão no IPCA, regressão mensal na variação do Brent em reais no mês e nos três anteriores, no regime atual da Petrobras;
    - projeção com o Brent observado e, adiante, o STEO, com o câmbio parado;
    - contribuição ao IPCA e variação de dezembro a dezembro;
    - sem tunes: o efeito no QPM vem do bloco de petróleo;
    - alimenta a energia a jusante ([ADR 0058](0058-energia-a-jusante.md)) e entra na assinatura da rodada.
- **Eletricidade** (`satelites/eletricidade`):
    - reservatórios do SIN (EAR do ONS) contra o mesmo dia dos dez anos anteriores;
    - energia elétrica no IPCA por dummies de mês e pela variação da EAR no mês anterior (bandeiras);
    - projeção de 3 meses;
    - sem tunes.

## Alternativas consideradas

- **Curva futura do Brent (ICE):** não há fonte pública aberta. O STEO é público e mensal.
- **Defasagem da gasolina e do diesel contra a paridade de importação:** pede preços de produtor e frete com histórico, que não estão em série aberta simples. Fica para depois.
- **Bandeiras tarifárias pela Aneel:** o portal de dados abertos da Aneel não foi acessível no ambiente de teste. A EAR do ONS cobre a hidrologia que move as bandeiras.

## Consequências

- **Combustíveis fora da amostra** (1 mês, com o Brent conhecido, desde out/2017):
    - gasolina, RMSE de 3,00 p.p. contra 3,38 da média (p = 0,07);
    - diesel, 2,98 contra 3,42 (p = 0,05);
    - gás de botijão, sem ganho.
- **Eletricidade:** o RMSE de 1 mês fica em 3,91 contra 3,94 da média do mesmo mês (p = 0,61). Não passa no próprio critério. A política tarifária (ICMS, bônus de Itaipu, contas de compensação) pesa mais que a hidrologia. O satélite vale como monitor dos reservatórios.
- **STEO de 03/12/2026:** Brent de 92 US$/barril no 1º trimestre de 2027 e de 77 no 4º. Diesel −7,6% e gasolina +1,0% no IPCA de 2027, com o câmbio parado.

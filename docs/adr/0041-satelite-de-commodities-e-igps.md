# ADR 0041 — Satélite de commodities e IGPs: IC-Br e ponte do IGP-M

- **Status:** Aceita (implementada na 1.13.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 4 (satélites "IGPs e atacado" e "Commodities e termos de troca", juntos)

## Contexto

O IGP-M indexa aluguéis, contratos e tarifas, e os clientes pedem a projeção dele coerente com o câmbio e o IPCA do cenário. O IGP-M segue o atacado, que segue as commodities em reais. O roadmap previa dois satélites, um de IGPs e um de commodities com as curvas do Banco Mundial e da EIA; as duas partes usam as mesmas séries (IC-Br, PTAX) e foram juntadas.

## Decisão

- **Commodities:** IC-Br do BCB (total, agropecuária, metal e energia) em reais e em dólares (dividido pela PTAX média do mês), com variações de 3 e 12 meses. Projeção dos preços em dólares: passeio aleatório, a referência difícil de bater para commodities.
- **Ponte do IGP-M:** MQO mensal desde 2005, sem 2020–21: \(g_t = c + \rho\,g_{t-1} + \beta_0\,\Delta ic_t + \beta_1\,\Delta ic_{t-1} + \gamma\,\pi_t\), com o IC-Br em reais e o IPCA. Hoje \(\rho\) = 0,44, \(\gamma\) = 0,59 e repasse de longo prazo do IC-Br de 0,17.
- **Premissas:** IC-Br em dólares parado; câmbio e IPCA das medianas do Focus (independente) ou da casa (condicionado). Projeção até dezembro do ano seguinte.
- **Sem ponte para o QPM:** o IGP-M não está no modelo.

## Resultado

IGP-M acumulado em 12 meses, fora da amostra desde 2012 (premissas da hora: IC-Br em reais parado, IPCA dos últimos 12 meses), RMSE em p.p.: ponte 5,5; passeio aleatório 7,6; Focus 4,7. Passa no critério (bate o passeio aleatório), mas o Focus erra menos: o valor do satélite é a coerência com o cenário, não bater o consenso.

## Alternativas

- **Curvas do Banco Mundial e da EIA para as commodities:** o Pink Sheet e o STEO são públicos, mas exigem coleta nova e só se atualizam a cada trimestre ou mês; ficam para uma revisão, como cenário alternativo ao passeio aleatório.
- **Termos de troca (FUNCEX, Ipeadata):** a fonte não é alcançada nesta máquina de desenvolvimento; o IC-Br em dólares fica como aproximação do preço das exportações.
- **IPA por estágio:** mais detalhe, mas a ponte direta com o IC-Br já captura o repasse principal; fica para quando houver uso para o IPA separado.

## Consequências

- A projeção do IGP-M depende muito da trajetória do câmbio: no modo condicionado, um câmbio da casa diferente do Focus muda o IGP-M do ano seguinte em mais de 1 p.p.
- Workflow `satelite-igp.yml`, dias úteis às 11h31 e depois de cada congelamento.

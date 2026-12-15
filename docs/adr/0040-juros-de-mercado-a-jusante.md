# ADR 0040 — Juros de mercado a jusante: Selic da projeção mais prêmio de prazo que volta à média

- **Status:** Aceita (implementada na 1.12.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 4 (bloco a jusante "Juros de mercado"); aplica o [ADR 0022](0022-blocos-a-jusante.md)

## Contexto

Clientes pedem a taxa prefixada de 1, 2 e 5 anos coerente com o cenário da casa. A curva não se projeta bem por modelo estatístico ([ADR 0039](0039-satelite-de-curva.md)); a projeção tem de vir da Selic do cenário e de uma hipótese para o prêmio.

## Decisão

- \(i_t(h) = \bar\imath_{t,h} + \pi_t(h)\): a Selic média projetada nos próximos \(h\) anos (depois do horizonte, a última) mais o prêmio de prazo.
- O prêmio parte do último medido pelo satélite de curva e volta à média desde 2010 com persistência trimestral de 0,8 (meia-vida de cerca de 3 trimestres). É julgamento: o prêmio não previu as taxas fora da amostra.
- Insumos (prêmio atual e médio) lidos da última edição do satélite na rodada e gravados na vintage; o congelamento refaz a conta sem rede.
- Tabela anual (4º trimestre) com os prefixados de 1, 2 e 5 anos, no cartão Contas derivadas e no relatório.

## Alternativas

- **Prêmio constante no último valor:** carrega para anos à frente um prêmio que hoje está perto do máximo histórico.
- **Juro real projetado pela inflação da casa:** sem o prêmio de risco de inflação, dava um juro real irrealista (acima de 10% em 5 anos); ficou de fora.

## Consequências

- Sem edição do satélite de curva, o bloco não aparece e a rodada registra o aviso.
- A Selic da casa domina os prazos curtos; o prêmio, os longos.

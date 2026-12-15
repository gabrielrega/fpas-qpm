# ADR 0036 — Contas fiscais a jusante: juros e resultado nominal pela taxa implícita histórica

- **Status:** Aceita (implementada na 1.10.0)
- **Data da decisão:** 2026-12-15
- **Origem:** roadmap, Fase 3 (bloco a jusante "Contas fiscais"); aplica o [ADR 0022](0022-blocos-a-jusante.md)

## Contexto

Com o bloco fiscal no modelo central ([ADR 0034](0034-bloco-fiscal-e-credibilidade.md)), o primário e a dívida bruta já saem da projeção. Faltam as contas que o cliente pede: juros nominais, resultado nominal (NFSP) e o primário em reais, ao lado da meta do governo central. O roadmap previa também a dívida pela dinâmica de r − g, mas ela agora é variável do modelo.

## Decisão

- `blocos.contas_fiscais` calcula, para a base e a casa, os juros nominais em 12 meses como \(k \times\) dívida média dos 4 trimestres anteriores \(\times\) Selic média dos últimos 4 trimestres \(/100\), com \(k\) a razão média dos últimos 8 trimestres (0,80 em dezembro de 2026). O resultado nominal é o primário menos os juros; o primário em reais usa o PIB nominal do bloco `blocos.pib_nominal`.
- A tabela anual (4º trimestre) mostra primário, meta do governo central (do `premissas.toml` do satélite fiscal), juros, resultado nominal, dívida bruta e primário em R$ bilhões, no cartão Contas derivadas e no relatório da rodada.
- Insumos baixados na rodada (SGS 5727, 5793, 13762 e 4189) e gravados na vintage; o congelamento refaz a conta sem rede.

## Alternativas

- **Juros pela taxa implícita da DBGG:** a série oficial da taxa implícita é da dívida líquida e muda de composição; a razão empírica em relação à Selic é mais estável e simples de explicar.
- **Receita pela elasticidade ao PIB nominal:** precisa do RTN do Tesouro (coleta nova); fica para a próxima versão, junto com a decomposição do satélite fiscal.
- **Dívida a jusante:** duplicaria a variável do modelo com outra conta; a dívida do bloco é a do QPM.

## Consequências

- Os juros respondem à Selic da casa com a composição da dívida dos últimos dois anos; uma mudança forte na composição (mais prefixados, por exemplo) leva tempo para aparecer em \(k\).
- O primário é o do setor público consolidado e a meta é do governo central: a diferença (regionais e estatais) aparece na comparação.
- O código do bloco entra na assinatura da vintage.

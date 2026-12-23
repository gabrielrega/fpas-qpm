# ADR 0074 — Nowcast da China: testado e não adotado

- **Status:** Aceita (implementada na 1.31.0)
- **Data da decisão:** 2026-12-23
- **Origem:** item 7.18 do roadmap; complementa o [ADR 0053](0053-satelite-de-economia-global.md)

## Contexto

O [ADR 0053](0053-satelite-de-economia-global.md) deixou o nowcast do PIB da China para quando houvesse série mensal pública. As fontes foram conferidas em 23/12/2026:

- **OCDE:** em dia, com PIB, comércio exterior, preços e confiança. A **produção industrial está corrompida**: o índice cai de 100 em 2019 para 34 em outubro de 2026.
- **NBS:** o site recusa acesso automático.
- **DBnomics:** a cópia do NBS parou em fevereiro de 2026 e só tem 13 meses de histórico.

## Decisão

O nowcast não entra. O satélite de economia global passa a mostrar os dados recentes da China na OCDE: PIB, exportações, importações e preços ao consumidor.

## Teste

Variação do PIB em 4 trimestres, explicada pela mudança dos indicadores desde o trimestre anterior, fora da amostra, 46 trimestres desde 2013, sem 2020–21. Referência: repetir o último valor, com RMSE de 0,92 p.p.

| Indicadores | RMSE, 1 mês | p | RMSE, 3 meses | p |
|---|---|---|---|---|
| Exportações | 0,86 | 0,10 | 0,91 | 0,66 |
| Importações | 0,93 | 0,70 | 0,90 | 0,62 |
| Exportações e confiança da indústria | 0,83 | 0,30 | 0,91 | 0,91 |
| Confiança do consumidor | 0,79 | 0,47 | 0,79 | 0,47 |

- Nenhum ganho é significativo a 5%, e o melhor caso não melhora com mais meses de informação, o que sugere acaso.
- De 2013 a 2019, repetir o último valor erra 0,18 p.p., e todos os modelos erram mais.
- O ganho aparente vem de poucos trimestres de 2022 e 2023, com lockdown e reabertura.

## Alternativas consideradas

- **Produção industrial da OCDE até 2017, antes da quebra:** não serve para prever hoje.
- **Indicador antecedente da OCDE:** é suavizado com dados posteriores e revisado, o que favoreceria o teste.

## Consequências

- Reabrir se surgir produção industrial ou vendas no varejo em série pública com histórico. Sem elas, um nowcast só acrescentaria ruído.
- A série de produção industrial da China na OCDE não deve ser usada.

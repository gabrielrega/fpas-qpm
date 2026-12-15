# ADR 0032 — Inflação por grupo e demanda e oferta como blocos a jusante simples

- **Status:** Aceita (implementada na 1.8.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 2 do roadmap (blocos a jusante)

## Contexto

Clientes pedem o IPCA por grupo (alimentos, industriais, serviços, administrados; livres × administrados) e os componentes do PIB pela ótica da demanda e da oferta. O QPM projeta só o núcleo e o não-núcleo, e o PIB.

## Decisão

- **Inflação por grupo.** Dentro de cada bloco do QPM, a diferença entre os dois grupos (serviços − industriais; administrados − alimentação no domicílio), tri anualizada e dessazonalizada como no pipeline, segue um AR(1) estimado de 2007 a 2025 (sem 2020–21), que parte da última diferença e volta à média. Com os pesos fixos do núcleo, cada grupo sai da taxa do bloco e da diferença, e a média ponderada volta exatamente à taxa do bloco: o IPCA por grupo é sempre coerente com a casa.
- **Demanda e oferta.** Cada componente das contas nacionais (índices dessazonalizados do SGS) cresce em 4 trimestres segundo uma regressão simples (2005 a 2025, sem 2020–21) no crescimento do PIB em 4 trimestres, na variação do hiato do câmbio real e, nas exportações, no hiato dos EUA; a agropecuária cresce a média histórica.
- Os dois rodam na rodada e no congelamento a partir de insumos gravados na vintage, entram no cartão *Contas derivadas* e no relatório.

## Alternativas

- **Usar o satélite de IPCA para dividir os grupos no curto prazo:** melhor nos primeiros meses, mas o satélite trabalha sem ajuste sazonal e por mês; fica para quando os satélites de alimentos e de administrados (também na Fase 2) estiverem prontos.
- **Fechar a identidade do PIB pela demanda:** exigiria estoques, discrepância e deflatores; os componentes são indicativos.
- **Bloco central de demanda:** só se um componente passar a importar para o modelo.

## Consequências

- O IPCA por grupo depende da divisão histórica: um choque de alimentos que a casa põe no não-núcleo aparece repartido entre alimentos e administrados pela diferença média, não pela origem. Os satélites de alimentos e de administrados vão corrigir isso.
- As elasticidades são de forma reduzida; o sinal do câmbio real nas exportações saiu negativo e fraco. Ficam visíveis na referência e devem ser revistas com a avaliação ex post.

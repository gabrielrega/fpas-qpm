# ADR 0025 — PIB nominal pelo deflator ancorado no IPCA e desemprego por Okun ancorado no último dado

- **Status:** Aceita (implementada na 1.3.0)
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 1 do roadmap (blocos a jusante)

## Contexto

Clientes e o bloco fiscal futuro precisam do PIB nominal e do desemprego, que o QPM não entrega. O modelo projeta PIB real e IPCA, e tem a lei de Okun nas equações, mas o desemprego está fora do filtro ([ADR 0012](0012-filtro-univariado.md)): a trajetória dele no estado do modelo não parte do dado.

## Decisão

- **Deflator do PIB** = IPCA médio do ano (crescimento da média anual do nível, reconstruído do IPCA tri anualizado do modelo) + a mediana, nos últimos 10 anos publicados, da diferença entre o deflator e o IPCA médio. A mediana é recalculada a cada vintage e gravada nos insumos. **PIB nominal** = PIB nominal do último ano publicado (BCB SGS 1207) encadeado pelo crescimento real e pelo deflator.
- **Desemprego** pela mesma equação de Okun do modelo (``tau1``, ``tau2``), rodada sobre o hiato filtrado desde o primeiro dado de desocupação; a NAIRU é o desemprego mais o hiato do desemprego no último trimestre observado, constante na projeção. A projeção parte exatamente do último dado e se move com o hiato projetado (base ou casa).
- Os dois rodam na rodada automática (base) e no congelamento (casa), a partir de insumos gravados na vintage (`jusante_insumos`), sem rede no congelamento. Não rodam no navegador durante a montagem.

## Alternativas

- **Deflator por termos de troca:** a diferença deflator − IPCA acompanha os preços de commodities (+4,8 p.p. em 2021, −1,5 p.p. em 2015). Fica para quando houver o satélite de commodities e termos de troca (Fase 4).
- **Média em vez de mediana** da diferença: a média de 2016–2025 é puxada por 2020–21; a mediana é mais estável.
- **NAIRU pela média de vários trimestres:** suaviza, mas cria um salto entre o último dado e o primeiro trimestre projetado.
- **Desemprego do estado do modelo:** não parte do dado, porque o desemprego está fora do filtro.

## Consequências

- O PIB nominal herda as limitações do IPCA projetado e ignora os termos de troca; em anos de choque de commodities, o erro do deflator domina.
- A NAIRU implícita segue o desemprego observado: com o mercado de trabalho apertado e o hiato do produto negativo (a tensão discutida no ADR 0012), ela fica baixa. O bloco projeta variações coerentes com o hiato, não o nível de equilíbrio.
- Massa salarial e rendimento ficam para o satélite de mercado de trabalho.

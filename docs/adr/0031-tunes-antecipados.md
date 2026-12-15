# ADR 0031 — Tunes antecipados, resolvidos junto com as surpresas

- **Status:** Aceita (implementada na 1.7.0); substitui em parte o [ADR 0014](0014-tunes-exatos-nao-antecipados.md): os tunes continuam exatos e com um choque por equação, mas podem ser antecipados
- **Data da decisão:** 2026-12-15
- **Origem:** Fase 2 do roadmap (blocos centrais)

## Contexto

Todo tune entrava como surpresa no trimestre dele. Uma trajetória de Selic anunciada, um reajuste contratado de energia ou de plano de saúde, um aumento de imposto já aprovado: os agentes conhecem esses choques antes, e as expectativas reagem antes. Como surpresas, o modelo subestima o efeito pelas expectativas (inflação esperada, juro real, câmbio pela paridade) e põe a reação toda no trimestre do tune.

## Decisão

- **Solução com termos à frente.** Para a forma estrutural ``A·E x(t+1) + B·x(t) + C·x(t−1) + D·e(t) + k = 0`` com solução ``x(t) = c + P·x(t−1) + Q·e(t)``, um choque conhecido k trimestres antes entra como ``Γ_k·e``, com ``Γ_k = J^k·Q`` e ``J = −(A·P + B)⁻¹·A``. A matriz J é calculada na solução e gravada na vintage.
- **Cada tune pode ser antecipado** (``"antecipado": true`` no arquivo da rodada; uma caixa na lista de tunes do painel). O tune antecipado é conhecido desde o início da projeção.
- **Solução conjunta.** Como o modelo é linear, a trajetória é a base mais a soma das respostas a cada choque. Todos os tunes, surpresas e antecipados, são resolvidos num único sistema linear com um choque por tune. Só com surpresas, o resultado é o mesmo do método anterior (trimestre a trimestre).
- **Decomposição:** os choques antecipados entram no grupo de choques deles com a resposta antecipada.
- A mesma conta está em `site/motor.js`, com teste de paridade.

## Alternativas

- **Antecipação parcial** (conhecida só alguns trimestres antes): mais realista para alguns casos, mas exige escolher um horizonte por tune; pode vir depois como número de trimestres de antecedência.
- **Manter só surpresas e corrigir as expectativas por tunes nelas:** o modelo não tem expectativas tunáveis à parte, e o resultado perderia a coerência do modelo.

## Consequências

- Com um tune antecipado, a trajetória muda antes do trimestre do tune (a inflação esperada e o câmbio reagem logo). Isso é o objetivo, mas pede cuidado: antecipar uma trajetória inteira de Selic muda o primeiro trimestre da projeção.
- Vintages anteriores à 1.7.0 não têm J: o painel desabilita a caixa e o congelamento recusa tunes antecipados nelas.

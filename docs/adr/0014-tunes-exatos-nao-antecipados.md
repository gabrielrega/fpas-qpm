# ADR 0014 — Tunes exatos, um choque por equação, não antecipados

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-13
- **Origem:** 0.1.0

## Contexto

O analista precisa impor trajetórias (Selic do Copom, IPCA dos próximos meses, premissas externas) sem quebrar a coerência do modelo, e saber o quanto cada imposição é plausível.

## Decisão

Cada variável tunável tem um choque associado (`TUNAVEIS`). O tune fixa a variável exatamente; o choque é escolhido trimestre a trimestre e não é antecipado pelos agentes. Dois tunes no mesmo trimestre não podem usar o mesmo choque. O tamanho do choque é mostrado em desvios-padrão.

## Alternativas

- **Choques antecipados** (trajetória conhecida pelos agentes): mais realista para política anunciada; exige resolver o modelo com expectativas condicionadas. No plano.
- **Edição direta dos números da projeção**: incoerente e sem registro do custo.
- **Tunes "suaves"** (penalidade em vez de valor exato): mais flexível, menos transparente.

## Consequências

- Uma trajetória de Selic imposta entra como surpresas sucessivas; o efeito via expectativas fica subestimado.
- Tunes acima de 2 desvios ficam marcados na interface e na lista de conferência da rodada.

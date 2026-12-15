# ADR 0004 — Taxas em capitalização contínua dentro do modelo

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-13
- **Origem:** 0.1.0

## Contexto

O modelo combina juros, inflação e crescimento em identidades (Fisher, anualização, câmbio nominal). Com taxas comuns, essas identidades são aproximações; com a Selic acima de 10% a.a., o erro não é desprezível.

## Decisão

Dentro do modelo, taxas são \(100\,\log(1 + r/100)\) e níveis são 100·log. Variações trimestrais são anualizadas por \(400\,\Delta\log\). A interface, o relatório e o congelamento convertem para % a.a. comum na exibição; os tunes entram em % comum e são convertidos.

## Alternativas

- **Taxas comuns no modelo**: mais simples de ler, mas com erro nas identidades.
- **Taxas trimestrais não anualizadas**: menos intuitivas para o analista.

## Consequências

- Toda série exibida passa por `motor.exibir`, e todo tune por `motor.alvo_linha`; o mesmo em `site/motor.js`.
- Parâmetros de longo prazo (`pi_ss`, `g_ss`) estão em taxa contínua: 3% comum é 2,956.

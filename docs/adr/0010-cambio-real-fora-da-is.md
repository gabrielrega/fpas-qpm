# ADR 0010 — Câmbio real fora da curva IS; IS recalibrada pelo teste

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-14
- **Origem:** 0.6.0; `analises/teste_curva_is.py`

## Contexto

A IS canônica tem o câmbio real nas condições monetárias (depreciação expansionista) e calibração genérica. A projeção do PIB tinha erro alto e viés para cima.

## Decisão

Com base no teste de 14/12/2026 (IS estimada com hiato HP e juro real de mercado; pseudo-OOS do PIB contra AR(1)): câmbio real fora da IS (\(b_4 = 1\)), peso do juro real 0,15 (era 0,14 via \(b_2 b_4\)) e hiato dos EUA 0,05 (era 0,20). O câmbio continua afetando a inflação pela Phillips.

## Alternativas

- **Manter o canal cambial na IS**: o sinal estimado foi o contrário (depreciação contracionista), coerente com o efeito de balanço e de confiança no Brasil.
- **Usar a IS estimada diretamente**: coeficiente do juro de −0,26 projetou pior que 0,15.

## Consequências

- O erro do PIB em 4 trimestres caiu de 4,65 para 3,91 p.p.; o modelo passou a bater o AR(1) de 6 a 8 trimestres, mas não até 4.
- Choques cambiais chegam à atividade só indiretamente (inflação, juros).

# ADR 0002 — Nuvem sem servidor: GitHub Actions, painel estático e motor duplicado em JavaScript

- **Status:** Aceita · registro retroativo, a revisar
- **Data da decisão:** 2026-12-13
- **Origem:** 0.1.0

## Contexto

O FPAS deve rodar sozinho, sob agenda, e o analista deve ver os resultados e montar a projeção da casa sem instalar nada. Não há orçamento nem vontade de manter servidor.

## Decisão

Rodar coleta, filtro, satélites e congelamento no GitHub Actions e publicar um painel estático no GitHub Pages. A projeção com tunes é refeita no navegador por `site/motor.js`, a partir da forma reduzida gravada na vintage; o congelamento refaz a mesma conta em Python. Um teste de paridade (`test_paridade_python_js`) garante que as duas dão o mesmo resultado. A rodada é enviada como arquivo por um commit no GitHub, que registra o autor.

## Alternativas

- **Aplicação com servidor** (Shiny, Streamlit, FastAPI): conta única em Python, mas exige hospedagem, autenticação e manutenção.
- **Só Python, com o analista rodando localmente**: sem interface comum e sem registro centralizado.
- **Projeção só no Actions, a cada tune**: lento demais para a montagem interativa.

## Consequências

- Toda mudança na conta da projeção (`qpm/motor.py`, `qpm/rodada.py`) precisa ser repetida em `site/motor.js`; a regra está no `CLAUDE.md` e o teste acusa a diferença.
- O painel não tem login: o repositório é público e só dados públicos entram.
- O congelamento depende de o analista ter acesso de escrita ao repositório.

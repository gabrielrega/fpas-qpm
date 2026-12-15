# CLAUDE.md — fpas-qpm

Guia para o Claude Code neste repositório. As convenções gerais da pasta `projetos` valem aqui; detalhes do projeto no `README.md`.

## Ficha

- **Pergunta**: Qual é a projeção da casa para hiato, IPCA, Selic, PIB e câmbio, montada sobre um QPM com julgamento registrado?
- **Status**: v1.0.0 (interface revista), na nuvem (Actions + Pages); calibração ainda em revisão.
- **Entradas**: Dados públicos (BCB SGS e Focus, IBGE SIDRA, FRED); tunes dos analistas em `rodadas/*.json`.
- **Saídas**: Vintages em `vintages/`, rodadas congeladas em `rodadas/*.resultado.json` com relatório (`.relatorio.md`/`.html`), painel no GitHub Pages.
- **Rodar**: `python -m pytest -q`; testes do modelo: `python -m analises.teste_curva_is --focus12m <csv>`, `python -m analises.teste_inflacao --focus12m <csv>` e `python -m analises.teste_filtro_multivariado`; `python -m qpm.rodada --forcar`; `python -m qpm.congelar rodadas/<arquivo>.json`; avaliação ex post: `python -m qpm.avaliar`; relatório da rodada: `python -m qpm.relatorio rodadas/<arquivo>.resultado.json`.
- **Pronto quando**: Testes passam (inclusive a paridade Python × JS), a rodada automática grava vintage e o congelamento gera o resultado.

## Regras

- Só dados públicos (regra da consultoria).
- Mudou a conta da projeção em `qpm/motor.py` ou `qpm/rodada.py`? Mude igual em `site/motor.js`; o teste de paridade acusa diferença. A interface (`site/app.js`) só exibe: nenhuma conta de projeção fora do `motor.js`.
- Satélites (`satelites/*`) só sugerem tunes; nada entra sozinho na base. Os satélites replicam skills: IPCA → `ipca-mensal`, PIB → `nowcast-pib-trimestral`; mudança de especificação vale para os dois lados. O satélite EUA (`satelites/externo`) não tem skill.
- Teste mudanças de modelo num branch `lab/*` antes do main: o main grava vintage a cada mudança do modelo.
- Não editar vintages nem resultados de rodadas já gravados: são o registro para a avaliação ex post.

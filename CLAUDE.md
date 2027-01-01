# CLAUDE.md — fpas-qpm

Guia para o Claude Code neste repositório. As convenções gerais da pasta `projetos` valem aqui; detalhes do projeto no `README.md`.

## Ficha

- **Pergunta**: Qual é a projeção da casa para hiato, IPCA, Selic, PIB e câmbio, montada sobre um QPM com julgamento registrado?
- **Status**: v1.41.0. Fases 0 a 7 do `ROADMAP.md` concluídas; o que sobrou está na seção "Em aberto" dele. No ar (Actions + Pages): QPM com blocos de crédito, fiscal, credibilidade e petróleo; 22 satélites; blocos a jusante; interface por telas. Decisões que não se deduzem do código: r − g, regra de Taylor e estados estacionários são calibrados por escolha (ADRs 0065 e 0066); potencial pela função de produção, estimado sem a pandemia (ADR 0084); desemprego neutro da casa de 5,5%, como tune em toda rodada (ADR 0085); blocos centrais e variantes de câmbio testados e deixados de fora (ADRs 0054, 0059 a 0063); nowcast da China não adotado (ADR 0074); alimentos e administrados saem numa sugestão só (ADR 0076). O histórico por versão está no `CHANGELOG.md`; as decisões, em `docs/adr/`.
- **Entradas**: Dados públicos (BCB SGS e Focus, IBGE SIDRA, FRED, Tesouro Direto, Ipeadata, ANP, ONS, EIA, Aneel, Tesouro Nacional, Receita Federal, OCDE); tunes dos analistas em `rodadas/*.json`; premissas digitadas em `satelites/{fiscal,eletricidade,combustiveis}/premissas.toml` (tributos dos combustíveis e bônus de Itaipu mudam no ano).
- **Saídas**: Vintages em `vintages/`, rodadas congeladas em `rodadas/*.resultado.json` com relatório (`.relatorio.md`/`.html`), painel no GitHub Pages e documentação em `/docs/` do mesmo site.
- **Rodar**: `python -m pytest -q`; testes do modelo: `python -m analises.teste_curva_is --focus12m <csv>`, `python -m analises.teste_inflacao --focus12m <csv>`, `python -m analises.teste_filtro_multivariado`, `python -m analises.estimar_variancias`, `python -m analises.teste_borda`, `python -m analises.teste_cunha`, `python -m analises.teste_ancora`, `python -m analises.estimacao_conjunta --fixar g1 g2 g3 --saida <json>` e `python -m analises.teste_estimacao --estimado <json>`, `python -m analises.teste_funcao_producao`, `python -m analises.teste_fase5`, `python -m analises.teste_energia`, `python -m analises.teste_nao_nucleo`, `python -m analises.teste_pib_anual_ptax`, `python -m analises.teste_cambio_7a`, `python -m analises.teste_nucleo_7c estimar --pasta <dir>` e depois `avaliar`; `python -m qpm.rodada --forcar`; `python -m qpm.congelar rodadas/<arquivo>.json`; avaliação ex post: `python -m qpm.avaliar`; dados brutos de uma vintage: `python -m fpas.brutos <vintage> --saida <dir>`; relatório da rodada: `python -m qpm.relatorio rodadas/<arquivo>.resultado.json`; documentação: `mkdocs build --strict` (ou `mkdocs serve`), com `pip install -r requirements-docs.txt`.
- **Pronto quando**: Testes passam (inclusive a paridade Python × JS e a cobertura da documentação), `mkdocs build --strict` passa, a rodada automática grava vintage e o congelamento gera o resultado.

## Regras

- Só dados públicos (regra da consultoria). Exceção liberada: Yahoo Finance no satélite de câmbio (ADR 0027).
- Mudou a conta da projeção em `qpm/motor.py`, `qpm/rodada.py`, `qpm/leque.py`, `qpm/decomposicao.py` ou `blocos/mercado.py`? Mude igual em `site/motor.js`; o teste de paridade acusa diferença. A interface (`site/app.js`) só exibe: nenhuma conta de projeção fora do `motor.js`.
- Satélites (`satelites/*`) só sugerem tunes; nada entra sozinho na base. Todo satélite segue o contrato de `fpas.satelite` (ficha, modos, edição padrão, relatório) e usa a coleta comum de `fpas.dados`; blocos a jusante (`blocos/`) não voltam para a projeção. O satélite de IPCA replica a skill `ipca-mensal` (mudança de especificação vale para os dois lados); os demais, inclusive o de PIB desde a 1.5.0, evoluem só no FPAS.
- Teste mudanças de modelo num branch `lab/*` antes do main: o main grava vintage a cada mudança do modelo.
- Satélite só grava edição com resultado novo, mesmo com `--forcar` (ADR 0075).
- Bibliotecas com versão fixa (ADR 0078): edite `requirements*.in` e gere os `.txt` (`docs/guias/atualizar-bibliotecas.md`).
- Não reescrever o histórico do main: ele guarda os dados brutos de cada vintage (ADR 0072).
- Não editar vintages nem resultados de rodadas já gravados: são o registro para a avaliação ex post.
- **Documentação a cada mudança, no mesmo commit.** Toda mudança no programa atualiza a documentação junto (ver `docs/guias/manter-a-documentacao.md`):
  - docstrings no estilo NumPy em toda função, classe e módulo público, com unidades e frequência das séries;
  - páginas de `docs/` afetadas (Diátaxis: `tutorial/`, `guias/`, `referencia/`, `explicacao/`); equação nova ou alterada vai em LaTeX na nota técnica (`docs/explicacao/nota-tecnica.md`);
  - decisão de modelagem ou de arquitetura ganha um ADR novo em `docs/adr/` (contexto, decisão, alternativas, consequências), listado em `docs/adr/index.md` e no `nav` do `mkdocs.yml`; ADR aceito não se edita, é substituído por outro;
  - parâmetro ou choque novo ganha descrição em `mkdocs_hooks.py` (as tabelas de calibração, choques, equações e tunáveis saem do código);
  - `CHANGELOG.md` e, se for o caso, `README.md` e `ROADMAP.md`.
  Os testes (`tests/test_documentacao.py`) e o `mkdocs build --strict` acusam o que faltar.

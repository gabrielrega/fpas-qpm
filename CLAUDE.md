# CLAUDE.md — fpas-qpm

Guia para o Claude Code neste repositório. As convenções gerais da pasta `projetos` valem aqui; detalhes do projeto no `README.md`.

## Ficha

- **Pergunta**: Qual é a projeção da casa para hiato, IPCA, Selic, PIB e câmbio, montada sobre um QPM com julgamento registrado?
- **Status**: v1.23.0 (Fase 5 em andamento: satélites de hiato, recessão e economia global, ADRs 0051 a 0053; Fase 4 concluída: satélites de safra, ADR 0049, e de atividade de alta frequência, ADR 0050; opções de projeção do câmbio, com BEER como tendência do câmbio real, ADR 0048; borda irregular: o trimestre em curso entra no filtro, ADR 0043; cunha do Focus 12 meses persistente, ADR 0044; meta efetiva do BC entre a percebida e a do CMN, ADR 0045; parâmetros do núcleo e desvios estimados juntos, com janela reservada, ADR 0046; revisão geral de 16/12/2026 concluída, ADR 0047, com pontos em aberto no ROADMAP. Fase 4 concluída: spread de crédito no modelo central, satélites de crédito, de curva, de commodities e IGPs, de contas externas, de safra e de alta frequência, e juros de mercado e contas externas a jusante. Fase 5: satélites feitos; blocos centrais (trabalho no filtro, primário de equilíbrio, juro neutro, expectativa de mercado) e cenários para clientes a seguir. Fase 3 concluída: bloco fiscal, credibilidade endógena e Focus 12 meses no modelo central, satélite fiscal e contas fiscais a jusante. 1.9.0: desvios dos choques estimados; Fase 2: tunes antecipados, inflação por grupo e demanda e oferta feitos, satélites de alimentos, administrados e serviços adiados. Fases 0 e 1 concluídas, com o desemprego a jusante ligado ao satélite de trabalho: satélites independentes, leque de incerteza, decomposição por choques, blocos a jusante e satélites de IPCA, PIB, trabalho, Copom, câmbio e EUA), na nuvem (Actions + Pages); Taylor e estados estacionários ainda calibrados.
- **Entradas**: Dados públicos (BCB SGS e Focus, IBGE SIDRA, FRED, Tesouro Direto, Ipeadata, ANP, ONS); tunes dos analistas em `rodadas/*.json`.
- **Saídas**: Vintages em `vintages/`, rodadas congeladas em `rodadas/*.resultado.json` com relatório (`.relatorio.md`/`.html`), painel no GitHub Pages e documentação em `/docs/` do mesmo site.
- **Rodar**: `python -m pytest -q`; testes do modelo: `python -m analises.teste_curva_is --focus12m <csv>`, `python -m analises.teste_inflacao --focus12m <csv>`, `python -m analises.teste_filtro_multivariado`, `python -m analises.estimar_variancias`, `python -m analises.teste_borda`, `python -m analises.teste_cunha`, `python -m analises.teste_ancora`, `python -m analises.estimacao_conjunta --fixar g1 g2 g3 --saida <json>` e `python -m analises.teste_estimacao --estimado <json>`; `python -m qpm.rodada --forcar`; `python -m qpm.congelar rodadas/<arquivo>.json`; avaliação ex post: `python -m qpm.avaliar`; relatório da rodada: `python -m qpm.relatorio rodadas/<arquivo>.resultado.json`; documentação: `mkdocs build --strict` (ou `mkdocs serve`), com `pip install -r requirements-docs.txt`.
- **Pronto quando**: Testes passam (inclusive a paridade Python × JS e a cobertura da documentação), `mkdocs build --strict` passa, a rodada automática grava vintage e o congelamento gera o resultado.

## Regras

- Só dados públicos (regra da consultoria). Exceção liberada: Yahoo Finance no satélite de câmbio (ADR 0027).
- Mudou a conta da projeção em `qpm/motor.py`, `qpm/rodada.py`, `qpm/leque.py`, `qpm/decomposicao.py` ou `blocos/mercado.py`? Mude igual em `site/motor.js`; o teste de paridade acusa diferença. A interface (`site/app.js`) só exibe: nenhuma conta de projeção fora do `motor.js`.
- Satélites (`satelites/*`) só sugerem tunes; nada entra sozinho na base. Todo satélite segue o contrato de `fpas.satelite` (ficha, modos, edição padrão, relatório) e usa a coleta comum de `fpas.dados`; blocos a jusante (`blocos/`) não voltam para a projeção. O satélite de IPCA replica a skill `ipca-mensal` (mudança de especificação vale para os dois lados); os demais, inclusive o de PIB desde a 1.5.0, evoluem só no FPAS.
- Teste mudanças de modelo num branch `lab/*` antes do main: o main grava vintage a cada mudança do modelo.
- Não editar vintages nem resultados de rodadas já gravados: são o registro para a avaliação ex post.
- **Documentação a cada mudança, no mesmo commit.** Toda mudança no programa atualiza a documentação junto (ver `docs/guias/manter-a-documentacao.md`):
  - docstrings no estilo NumPy em toda função, classe e módulo público, com unidades e frequência das séries;
  - páginas de `docs/` afetadas (Diátaxis: `tutorial/`, `guias/`, `referencia/`, `explicacao/`); equação nova ou alterada vai em LaTeX na nota técnica (`docs/explicacao/nota-tecnica.md`);
  - decisão de modelagem ou de arquitetura ganha um ADR novo em `docs/adr/` (contexto, decisão, alternativas, consequências), listado em `docs/adr/index.md` e no `nav` do `mkdocs.yml`; ADR aceito não se edita, é substituído por outro;
  - parâmetro ou choque novo ganha descrição em `mkdocs_hooks.py` (as tabelas de calibração, choques, equações e tunáveis saem do código);
  - `CHANGELOG.md` e, se for o caso, `README.md` e `ROADMAP.md`.
  Os testes (`tests/test_documentacao.py`) e o `mkdocs build --strict` acusam o que faltar.

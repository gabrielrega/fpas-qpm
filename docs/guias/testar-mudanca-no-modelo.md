# Testar uma mudança no modelo

Mudar equações, calibração, observáveis ou coleta gera vintage nova no `main`. Por isso, toda mudança de modelo passa antes por um branch `lab/*`.

## 1. Crie o branch

```bash
git checkout -b lab/minha-mudanca
```

## 2. Mude e teste fora da amostra

Edite `qpm/modelo.py` (ou `motor.py`, `dados.py`). Para comparar com a versão atual, use os testes de `analises/`, que resolvem variantes do modelo sem alterá-lo:

```bash
python -m analises.teste_curva_is --focus12m focus12m.csv
python -m analises.teste_inflacao --focus12m focus12m.csv
python -m analises.teste_filtro_multivariado
python -m analises.estimar_variancias      # desvios dos choques e cobertura do leque
```

O critério é o erro fora da amostra (RMSE e viés por horizonte) contra a versão atual e contra benchmarks simples. Registre os números.

## 3. Mantenha a paridade com o painel

Se a mudança altera a conta da projeção (`qpm/motor.py` ou `qpm/rodada.py`), repita em `site/motor.js`. O teste `test_paridade_python_js` acusa a diferença.

## 4. Rode no laboratório

```bash
python -m pytest -q
git push -u origin lab/minha-mudanca
```

O workflow *Laboratório* roda testes, a rodada e os satélites no próprio branch e grava os resultados lá, sem tocar no `main`. Confira a vintage gerada.

## 5. Documente e leve para o main

No mesmo commit da mudança ([guia](manter-a-documentacao.md)):

- ADR novo com contexto, decisão, alternativas testadas e consequências (com os números do teste);
- nota técnica, se mudou uma equação;
- docstrings das funções alteradas;
- CHANGELOG com a versão nova.

Depois, leve ao `main` (cherry-pick ou merge). A rodada automática grava a vintage nova.

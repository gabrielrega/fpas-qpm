"""A documentação faz parte do programa: estes testes falham quando uma função
pública fica sem docstring ou com parâmetro não documentado, quando falta a
descrição de um parâmetro do modelo na nota técnica ou quando um ADR não
está no índice. Rodam sem rede. python -m pytest -q"""
import ast
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
PACOTES = ["qpm", "satelites", "analises", "fpas", "blocos"]


def _publicas():
    for pac in PACOTES:
        for f in sorted((RAIZ / pac).rglob("*.py")):
            arv = ast.parse(f.read_text())
            yield f, None, arv
            for no in arv.body:
                if isinstance(no, (ast.FunctionDef, ast.ClassDef)) and not no.name.startswith("_"):
                    yield f, no, arv
                    if isinstance(no, ast.ClassDef):
                        for m in no.body:
                            if isinstance(m, ast.FunctionDef) and not m.name.startswith("_"):
                                yield f, m, arv


@pytest.mark.parametrize("arquivo,no,arv", list(_publicas()),
                         ids=lambda x: (x.name if isinstance(x, (ast.FunctionDef, ast.ClassDef))
                                        else str(x.relative_to(RAIZ)) if isinstance(x, Path) else ""))
def test_docstring_numpy(arquivo, no, arv):
    """Módulos, classes e funções públicas têm docstring; funções com
    parâmetros têm a seção Parameters (estilo NumPy) com todos eles."""
    alvo = no or arv
    doc = ast.get_docstring(alvo)
    assert doc, f"{arquivo.relative_to(RAIZ)}:{getattr(no, 'name', 'módulo')} sem docstring"
    if isinstance(no, ast.FunctionDef):
        args = [a.arg for a in no.args.args + no.args.kwonlyargs if a.arg not in ("self", "cls")]
        if args:
            assert "Parameters\n----------" in doc, f"{no.name}: falta a seção Parameters"
            for a in args:
                assert re.search(rf"\b{a}\b", doc), f"{no.name}: parâmetro {a} não documentado"


def test_parametros_descritos():
    """Todo parâmetro e choque do modelo tem descrição na nota técnica (o hook
    do MkDocs monta a tabela de calibração a partir delas)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mkdocs_hooks", RAIZ / "mkdocs_hooks.py")
    h = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    from qpm import modelo as M
    sem = [p for p in M.PARAMETROS if p not in h.DESCRICAO_PARAMETROS]
    assert not sem, f"parâmetros sem descrição em mkdocs_hooks.py: {sem}"
    sem = [c for c in M.CHOQUES if c not in h.DESCRICAO_CHOQUES]
    assert not sem, f"choques sem descrição em mkdocs_hooks.py: {sem}"


def test_adrs_no_indice():
    """Todo ADR em docs/adr está listado no índice e tem as quatro seções."""
    pasta = RAIZ / "docs" / "adr"
    indice = (pasta / "index.md").read_text()
    for f in sorted(pasta.glob("[0-9][0-9][0-9][0-9]-*.md")):
        assert f.name in indice, f"{f.name} fora de docs/adr/index.md"
        texto = f.read_text()
        for secao in ["## Contexto", "## Decisão", "## Alternativas", "## Consequências"]:
            assert secao in texto, f"{f.name}: falta {secao}"

"""Workflows que gravam no repositório partem da ponta do branch, e cada
workflow de satélite roda o satélite cuja saída grava."""
import re
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parent.parent / ".github" / "workflows"
GRAVAM = sorted(p.name for p in PASTA.glob("*.yml") if "git pull --rebase" in p.read_text(encoding="utf-8"))


def test_ha_workflows_que_gravam():
    assert "rodada.yml" in GRAVAM


@pytest.mark.parametrize("nome", GRAVAM)
def test_checkout_da_ponta_do_branch(nome):
    """Sem ``ref``, quem esperou na fila não vê o commit anterior e o push conflita."""
    texto = (PASTA / nome).read_text(encoding="utf-8")
    passo = texto.split("uses: actions/checkout@v4", 1)[1].split("- uses:", 1)[0]
    assert "ref: ${{ github.ref_name }}" in passo


@pytest.mark.parametrize("nome", sorted(p.name for p in PASTA.glob("satelite-*.yml")))
def test_workflow_roda_o_proprio_satelite(nome):
    """O módulo executado é o da pasta ``saida/`` que entra no commit."""
    texto = (PASTA / nome).read_text(encoding="utf-8")
    roda = set(re.findall(r"python -m satelites\.(\w+)\.rodar", texto))
    grava = set(re.findall(r"git add satelites/(\w+)/saida", texto))
    assert roda and roda == grava


@pytest.mark.parametrize("nome", ["requirements", "requirements-docs"])
def test_bibliotecas_com_versao_fixa(nome):
    """Toda biblioteca instalada no Actions tem versão exata, inclusive as do ``.in`` (ADR 0078)."""
    raiz = PASTA.parent.parent
    norm = lambda s: re.sub(r"[-_.]+", "-", s).lower()
    fixas = [l for l in (raiz / f"{nome}.txt").read_text(encoding="utf-8").splitlines() if l and not l.lstrip().startswith("#")]
    assert fixas and all(re.match(r"[\w.-]+(\[[\w,]+\])?==[\w.]+", l) for l in fixas)
    diretas = re.findall(r"^([A-Za-z][\w.-]*)", (raiz / f"{nome}.in").read_text(encoding="utf-8"), re.M)
    assert {norm(d) for d in diretas} <= {norm(re.split(r"[=\[]", l)[0]) for l in fixas}

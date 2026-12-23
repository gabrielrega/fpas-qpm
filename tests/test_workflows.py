"""Workflows que gravam no repositório partem da ponta do branch."""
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

"""Leitura de Excel: o Actions só instala o requirements.txt, e sem o leitor a coleta cai calada na cópia local."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_leitor_instalado_e_declarado():
    import python_calamine  # noqa: F401
    assert "python-calamine" in (RAIZ / "requirements.txt").read_text(encoding="utf-8")


def test_toda_leitura_de_excel_usa_o_leitor():
    n = 0
    for pasta in ("qpm", "fpas", "blocos", "satelites", "analises"):
        for arq in (RAIZ / pasta).rglob("*.py"):
            for m in re.finditer(r"pd\.read_excel\((?:.*?\n?){1,4}?.*?\)\n", arq.read_text(encoding="utf-8")):
                n += 1
                assert 'engine="calamine"' in m.group(0), arq
    assert n >= 2

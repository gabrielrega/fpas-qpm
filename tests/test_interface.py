"""Interface (site/): estrutura das telas e funções de exibição do motor.js."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
HTML = (RAIZ / "site" / "index.html").read_text(encoding="utf-8")
APP = (RAIZ / "site" / "app.js").read_text(encoding="utf-8")


def test_abas_e_telas():
    """Cada aba tem a sua seção, na mesma ordem do app.js, e a primeira é a da casa."""
    abas = re.findall(r'data-aba="(\w+)"', HTML)
    assert abas == json.loads(re.search(r"const ABAS = (\[.*?\]);", APP).group(1))
    assert abas[0] == "visao"
    for a in abas:
        assert f'<section id="{a}"' in HTML


def test_ids_usados_existem():
    """Todo ``$("#id")`` do app.js existe no index.html ou é criado pelo próprio app.js."""
    ids = set(re.findall(r'\bid="([\w-]+)"', HTML)) | set(re.findall(r'\bid="([\w-]+)"', APP))
    usados = set(re.findall(r'\$\$?\("#([\w-]+)', APP))
    assert not usados - ids


def test_variaveis_da_tela_da_rodada():
    """Toda variável que o modelo exibe tem lugar na tela da rodada."""
    from qpm import modelo as M
    bloco = APP[APP.index("const GRUPOS_VAR"):]
    bloco = bloco[: bloco.index("];\n")]
    assert set(M.ROTULOS) | {"S"} <= set(re.findall(r'"([A-Z][A-Z0-9_]*)"', bloco))


@pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")
def test_por_ano_serie(tmp_path):
    """Valor do 4º trimestre e média do ano, só com os quatro trimestres."""
    (tmp_path / "t.mjs").write_text(f"""
import {{ porAnoSerie }} from "{(RAIZ / 'site' / 'motor.js').as_uri()}";
console.log(JSON.stringify(porAnoSerie(["2026Q3", "2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4", "2028Q1"], [1, 2, 3, 4, 5, 8, null])));
""")
    out = json.loads(subprocess.check_output(["node", str(tmp_path / "t.mjs")]))
    assert out == {"2026": {"t4": 2, "media": None}, "2027": {"t4": 8, "media": 5}}

"""Testes do motor (rodam sem rede). python -m pytest -q"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qpm import congelar, motor, rodada
from qpm import modelo as M

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def sol():
    return motor.resolver(motor.ler_modelo())


def estado_ss(sol, n=3000):
    x = np.zeros(len(sol.modelo.variaveis))
    for _ in range(n):
        x = sol.c + sol.P @ x
    return x


def test_estado_estacionario(sol):
    m = sol.modelo
    x = estado_ss(sol)
    p = M.PARAMETROS
    assert x[m.idx("D4L_CPI")] == pytest.approx(p["pi_ss"], abs=1e-6)
    assert x[m.idx("RR_BAR")] == pytest.approx(p["rrrw_ss"] + p["dz_ss"] + p["prem_ss"], abs=1e-6)
    assert x[m.idx("RS")] == pytest.approx(x[m.idx("RR_BAR")] + p["pi_ss"], abs=1e-6)
    assert x[m.idx("L_GDP_GAP")] == pytest.approx(0, abs=1e-8)


def test_choque_monetario(sol):
    """Alta de juros: hiato e inflação caem, câmbio real aprecia."""
    m = sol.modelo
    x = estado_ss(sol)
    e = np.zeros(len(m.choques)); e[m.choques.index("SHK_RS")] = 1.0
    x1 = sol.c + sol.P @ x + sol.Q @ e
    traj = [x1]
    for _ in range(8):
        traj.append(sol.c + sol.P @ traj[-1])
    traj = np.array(traj) - x
    assert traj[0, m.idx("RS")] > 0
    assert traj[0, m.idx("L_Z_GAP")] < 0
    assert traj[2, m.idx("L_GDP_GAP")] < 0
    assert traj[4, m.idx("D4L_CPI")] < 0


def test_tunes_exatos(sol):
    m = sol.modelo
    x = estado_ss(sol)
    tunes = [{"var": "RS", "passo": 1, "valor": 15.0},
             {"var": "D4L_CPI", "passo": 1, "valor": 4.5},
             {"var": "S", "passo": 2, "valor": 5.5},
             {"var": "L_GDP_GAP", "passo": 3, "valor": -1.0}]
    X, _ = motor.projetar(sol, x, 8, tunes)
    ex = lambda v, p: motor.exibir(v, X[p - 1, m.idx("L_S" if v == "S" else v)])
    assert ex("RS", 1) == pytest.approx(15.0, abs=1e-9)
    assert ex("D4L_CPI", 1) == pytest.approx(4.5, abs=1e-9)
    assert ex("S", 2) == pytest.approx(5.5, abs=1e-9)
    assert ex("L_GDP_GAP", 3) == pytest.approx(-1.0, abs=1e-9)


def test_tunes_conflitantes(sol):
    x = estado_ss(sol)
    with pytest.raises(ValueError):
        motor.projetar(sol, x, 4, [{"var": "DLA_CPI", "passo": 1, "valor": 4},
                                   {"var": "D4L_CPI", "passo": 1, "valor": 4}])


def base_simulada(sol, T=60, semente=1):
    """Base sintética simulada pelo próprio modelo, no formato de dados.montar."""
    m = sol.modelo
    rng = np.random.default_rng(semente)
    sig = np.array([M.CHOQUES[s] for s in m.choques])
    x = estado_ss(sol)
    for v in ["L_GDP", "L_GDP_BAR", "L_Z", "L_Z_BAR"]:
        x[m.idx(v)] = 0.0
    x[m.idx("L_S")] = 100 * np.log(5.0)
    linhas = []
    for _ in range(T):
        x = sol.c + sol.P @ x + sol.Q @ (rng.standard_normal(len(sig)) * sig)
        linhas.append(x.copy())
    X = np.array(linhas)
    idx = pd.period_range("2010Q1", periods=T, freq="Q")
    base = pd.DataFrame({v: X[:, m.idx(v)] for v in M.OBSERVAVEIS}, index=idx)
    base["PTAX"] = np.exp(X[:, m.idx("L_S")] / 100)
    return base, X


def test_kalman_recupera_hiato(sol):
    m = sol.modelo
    base, X = base_simulada(sol, T=120)
    _, _, xs = rodada.estimar(base)
    hv, he = X[20:, m.idx("L_GDP_GAP")], xs[20:, m.idx("L_GDP_GAP")]
    assert np.corrcoef(hv, he)[0, 1] > 0.8


@pytest.fixture(scope="module")
def estado(sol):
    base, _ = base_simulada(sol)
    m, s, xs = rodada.estimar(base)
    T = base.index[-1]
    cp = [{"var": "DLA_CPI", "trimestre": str(T + 1), "valor": 5.0, "fonte": "teste", "auto": True},
          {"var": "DLA_CPI", "trimestre": str(T + 2), "valor": 4.0, "fonte": "teste", "auto": True},
          {"var": "RS", "trimestre": str(T + 1), "valor": 13.0, "fonte": "teste", "auto": True}]
    return json.loads(json.dumps(rodada.montar_estado(base, m, s, xs, "2026-01-01", {"fontes": {}}, {}, cp)))


TUNES = [{"var": "RS", "trimestre": None, "valor": 14.75},
         {"var": "D4L_CPI", "trimestre": None, "valor": 4.2},
         {"var": "S", "trimestre": None, "valor": 5.45},
         {"var": "DLA_GDP", "trimestre": "1", "valor": 1.0}]


def _tunes(estado):
    p = estado["trimestres_proj"]
    out = []
    for t, q in zip(TUNES, [p[0], p[0], p[1], p[2]]):
        out.append(dict(t, trimestre=q))
    return out


def test_congelar_valida(estado):
    tunes = _tunes(estado)
    assert congelar.validar(estado, {"tunes": tunes}) == []
    ruim = tunes + [{"var": "DLA_CPI", "trimestre": tunes[1]["trimestre"], "valor": 3}]
    assert congelar.validar(estado, {"tunes": ruim})


@pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")
def test_paridade_python_js(estado, tmp_path):
    """A interface (site/motor.js) precisa dar o mesmo resultado que o
    congelamento em Python."""
    tunes = _tunes(estado)
    serie_py, anual_py, _, _ = congelar.calcular(estado, tunes)
    (tmp_path / "estado.json").write_text(json.dumps(estado))
    (tmp_path / "tunes.json").write_text(json.dumps(tunes))
    script = f"""
import {{ calcular }} from "{(RAIZ / 'site' / 'motor.js').as_uri()}";
import fs from "fs";
const e = JSON.parse(fs.readFileSync("{tmp_path / 'estado.json'}"));
const t = JSON.parse(fs.readFileSync("{tmp_path / 'tunes.json'}"));
const r = calcular(e, t);
console.log(JSON.stringify({{serie: r.serie, anual: r.anual}}));
"""
    (tmp_path / "t.mjs").write_text(script)
    out = json.loads(subprocess.check_output(["node", str(tmp_path / "t.mjs")]))
    for k, v in serie_py.items():
        a = np.array(v, float); b = np.array(out["serie"][k], float)
        assert np.allclose(a, b, atol=2e-4), k
    assert len(anual_py) == len(out["anual"])
    for a, b in zip(anual_py, out["anual"]):
        for k in a:
            if a[k] is None:
                assert b[k] is None
            else:
                assert a[k] == pytest.approx(b[k], abs=0.011), (a["ano"], k)


def test_combinar_curto_prazo(estado):
    """Tune do analista substitui o automático no mesmo trimestre e choque."""
    p = estado["trimestres_proj"]
    analista = [{"var": "D4L_CPI", "trimestre": p[0], "valor": 4.0}]  # mesmo choque do DLA_CPI automático
    t = motor.combinar(estado["curto_prazo"], analista)
    assert [x["var"] for x in t if x["trimestre"] == p[0]].count("DLA_CPI") == 0
    assert any(x["var"] == "RS" and x["trimestre"] == p[0] for x in t)
    assert any(x["var"] == "DLA_CPI" and x["trimestre"] == p[1] for x in t)
    assert motor.combinar(estado["curto_prazo"], analista, usar_auto=False) == analista


def test_base_respeita_curto_prazo(estado):
    i = estado["trimestres_proj"]
    assert estado["base"]["DLA_CPI"][0] == pytest.approx(5.0, abs=1e-3)
    assert estado["base"]["RS"][0] == pytest.approx(13.0, abs=1e-3)
    assert estado["base"]["DLA_CPI"][1] == pytest.approx(4.0, abs=1e-3)

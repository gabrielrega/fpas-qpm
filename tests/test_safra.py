"""Testes do satélite de safra e da agropecuária no bloco de demanda e oferta (sem rede)."""
import json

import numpy as np
import pandas as pd
import pytest

from blocos import demanda_oferta as do
from satelites.safra import safra_modelo as sm


def _dados(anos=range(2006, 2027), seed=1):
    """LSPA, PAM e valor adicionado sintéticos: o VA segue as lavouras."""
    rng = np.random.default_rng(seed)
    meses = pd.period_range(f"{anos[0]}-01", f"{anos[-1]}-12", freq="M")
    prod = {k: 100.0 for k in sm.LAVOURAS}
    L = []
    for a in anos:
        fim = {k: prod[k] * (1 + rng.normal(0.02, 0.1)) for k in sm.LAVOURAS}
        for m in range(1, 13):
            L.append({k: prod[k] + (fim[k] - prod[k]) * m / 12 for k in sm.LAVOURAS})
        prod = fim
    L = pd.DataFrame(L, index=meses)
    P = pd.DataFrame({g: 10.0 + i for i, g in enumerate(sm.PAM)}, index=list(anos))
    Lf = sm.final(L)
    q = pd.period_range(f"{anos[0]}Q1", f"{anos[-1]}Q4", freq="Q")
    va = pd.Series(100.0, index=q)
    for a in anos[1:]:
        c = sm.lavouras_trimestre(a, Lf.loc[a], Lf.loc[a - 1], sm.pesos(a, P, Lf))
        for t in range(4):
            qq = pd.Period(f"{a}Q{t + 1}", freq="Q")
            va[qq] = va[qq - 4] * (1 + (1 + 0.6 * c[t] + rng.normal(0, 0.5)) / 100)
    return L, P, va


def test_lavouras_trimestre_pondera_pelo_calendario():
    w = pd.Series(1.0, index=list(sm.LAVOURAS))
    Q0 = pd.Series(100.0, index=list(sm.LAVOURAS))
    Q = Q0.copy()
    Q["soja"] = 110.0          # soja só no 1º e 2º trimestres
    c = sm.lavouras_trimestre(2026, Q, Q0, w)
    assert c[0] > c[1] > 0 and c[2] == pytest.approx(0) and c[3] == pytest.approx(0)
    assert all(abs(sum(cal) - 1) < 1e-9 for _, _, cal in sm.LAVOURAS.values())


def test_ponte_recupera_coeficientes_e_avaliacao_bate_a_media():
    L, P, va = _dados()
    H = sm.historico(L, P, va)
    p = sm.ponte(H)
    assert p["b"] == pytest.approx(0.6, abs=0.05) and p["a"] == pytest.approx(1.0, abs=0.3)
    av = sm.avaliar(L, P, va, H)
    assert av["tabela"][-1][1] < av["tabela"][-1][2]             # com a safra quase fechada, bate a média
    assert av["tabela"][-1][1] < av["tabela"][0][1]              # mais informação, menos erro


def test_projetar_usa_o_divulgado_e_o_satelite():
    L, P, va = _dados()
    H = sm.historico(L, P, va)
    va = va[va.index <= pd.Period("2026Q2", freq="Q")]
    nominal = pd.DataFrame({"agro": 5.0, "pib": 100.0}, index=va.index)
    r = sm.projetar(L, P, H, nominal, va)
    assert r["ano"] == 2026 and r["divulgado"] == [True, True, False, False]
    assert r["va"][2] == pytest.approx(r["modelo"][2]) and r["contribuicao"][0] == pytest.approx(0.05 * r["va"][0])


def test_demanda_oferta_usa_a_safra(tmp_path):
    ed = {"edicao": "2026-11", "dados": {"trimestres": ["2026Q3", "2026Q4"], "va": [5.0, -3.0], "divulgado": [True, False]}}
    arq = tmp_path / "ultima.json"
    arq.write_text(json.dumps(ed))
    s = do.ler_safra(arq)
    assert s == {"edicao": "2026-11", "va": {"2026Q4": -3.0}}
    assert do.ler_safra(tmp_path / "nada.json") is None
    q = pd.period_range("2005Q1", "2026Q3", freq="Q")
    niv = pd.DataFrame({k: 100 * 1.02 ** (np.arange(len(q)) / 4) for k in do.COMPONENTES}, index=q)
    th = [str(x) for x in q]
    hist = {"D4L_GDP": [2.0] * len(q), "L_Z_GAP": [0.0] * len(q), "L_GDP_RW_GAP": [0.0] * len(q)}
    ins = do.insumos(niv, th, hist, safra=s)
    tp = ["2026Q4", "2027Q1"]
    proj = {"D4L_GDP": [2.0, 2.0], "L_Z_GAP": [0.0, 0.0], "L_GDP_RW_GAP": [0.0, 0.0]}
    r = do.projetar(ins, th, tp, hist, proj)
    assert r["trimestral"]["agro"][0] == pytest.approx(-3.0)
    assert r["trimestral"]["agro"][1] == pytest.approx(ins["agro"]["coef"]["const"], abs=1e-3)

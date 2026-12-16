"""Testes do satélite e do bloco de contas externas (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from blocos import contas_externas as bce
from satelites.contas_externas import ce_modelo as cm

INI = {"exp": [100.0] * 4, "imp": [80.0] * 4, "serv": [-10.0] * 4, "renda1": [-15.0] * 4, "renda2": [1.0] * 4, "idp": [20.0] * 4,
       "icbr": [100.0] * 4, "fx": [5.0] * 4, "pib_usd": [400.0] * 4, "pib_brl": 2000.0}


def test_razoes_paradas_mantem_tc_no_pib():
    s = bce.simular(None, INI, [2.0] * 8, [5.0] * 8, [0.0] * 8)
    # PIB nominal e câmbio parados: fluxos repetem e a razão fica igual
    assert s["tc_pib"][-1] == pytest.approx(100 * 4 * (100 - 80 - 10 - 15 + 1) / 400)
    assert s["nfe_pib"][-1] == pytest.approx(-s["tc_pib"][-1] - s["idp_pib"][-1])
    # câmbio dobra: PIB em dólares cai à metade e os fluxos acompanham (razões paradas)
    s2 = bce.simular(None, INI, [2.0] * 8, [10.0] * 8, [0.0] * 8)
    assert s2["tc_pib"][-1] == pytest.approx(s["tc_pib"][-1])
    assert s2["pib_usd"][-1] == pytest.approx(200.0, rel=1e-3)


def test_elasticidades_respondem_ao_cambio():
    coef = {"ax": 0.0, "bx": 1.0, "am": 0.0, "bm": 2.0, "cm": -0.5}
    base = bce.simular(coef, INI, [0.0] * 4, [5.0] * 4, [0.0] * 4)
    dep = bce.simular(coef, INI, [0.0] * 4, [5.5] * 4, [0.0] * 4)
    assert dep["imp"][-1] < base["imp"][-1]
    assert dep["bc_pib"][-1] > base["bc_pib"][-1]


def test_projetar_anual():
    ins = {"ultimo": "2026Q3", "coef": None, "ini": INI}
    tp = ["2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4"]
    proj = {"D4L_GDP": [2.0] * 5, "D4L_CPI": [4.0] * 5, "S": [5.0] * 5}
    out = bce.projetar(ins, tp, proj)["anual"]
    assert [a["ano"] for a in out] == [2026, 2027]
    assert out[0]["tc"] < 0 and out[0]["tc_usd"] <= 0   # US$ bilhões; nos números do teste, perto de zero
    assert bce.projetar(ins, tp, {"S": [5.0] * 5}) == {}


def _series(n=270, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2003-01-01", periods=n, freq="MS")
    t = np.arange(n)
    ic = 100 * np.exp(np.cumsum(rng.normal(0, 2, n)) / 100)
    ibc = 100 * np.exp(0.002 * t)
    fx = 3 + 0.01 * t
    exp_ = 10000 * (ic / 100) ** 0.8 * np.exp(0.003 * t)
    imp = 8000 * (ibc / 100) ** 2 * np.exp(0.001 * t)
    return {"exp": pd.Series(exp_, idx), "imp": pd.Series(imp, idx), "serv": pd.Series(-1000.0, idx), "renda1": pd.Series(-1500.0, idx),
            "renda2": pd.Series(100.0, idx), "tc": pd.Series(exp_ - imp - 2400, idx), "idp": pd.Series(2000.0, idx),
            "pib_brl": pd.Series(1e7 * np.exp(0.008 * t), idx), "icbr_usd": pd.Series(ic, idx), "ibc": pd.Series(ibc, idx),
            "ptax": pd.Series(fx, idx), "ipca": pd.Series(0.4, idx)}


def test_estimar_e_avaliar():
    b = cm.trimestral(_series())
    c = cm.estimar(b)
    assert c["bx"] == pytest.approx(0.8, abs=0.1)
    ini = cm.ponto_de_partida(b)
    assert len(ini["exp"]) == 4 and len(ini["pib_usd"]) == 4
    av = cm.avaliar(b, horizontes=(4,), inicio="2014Q1")
    assert av[4]["n"] > 10 and av[4]["razoes"] is not None

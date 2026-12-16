"""Testes do satélite de commodities e IGPs (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from satelites.igp import igp_modelo as im


def _series(n=240, seed=2):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2005-01-01", periods=n, freq="MS")
    dic = rng.normal(0, 2, n)
    ipca = 0.4 + rng.normal(0, 0.1, n)
    g = np.zeros(n)
    for t in range(1, n):
        g[t] = 0.05 + 0.4 * g[t - 1] + 0.05 * dic[t] + 0.06 * dic[t - 1] + 0.6 * ipca[t] + rng.normal(0, 0.05)
    icbr = 100 * np.exp(np.cumsum(dic) / 100)
    ptax = pd.Series(np.linspace(2, 5, n), idx)
    return {"igpm": pd.Series(g, idx), "ipa": pd.Series(g, idx), "icbr": pd.Series(icbr, idx), "agro": pd.Series(icbr, idx),
            "metal": pd.Series(icbr, idx), "energia": pd.Series(icbr, idx), "icbr_usd": pd.Series(icbr, idx) / ptax,
            "ipca": pd.Series(ipca, idx), "ptax": ptax}


def test_ponte_recupera_coeficientes():
    b = im.mensal(_series())
    p = im.estimar(b)
    assert p["rho"] == pytest.approx(0.4, abs=0.05)
    assert p["gamma"] == pytest.approx(0.6, abs=0.1)
    assert p["b1"] == pytest.approx(0.06, abs=0.01)


def test_projecao_converge_e_acumulado():
    b = im.mensal(_series())
    p = {"c": 0.0, "rho": 0.5, "b0": 0.0, "b1": 0.0, "gamma": 1.0}
    pr = im.projetar(b, p, np.zeros(60), np.full(60, 0.3))
    assert pr[-1] == pytest.approx(0.6, abs=1e-6)          # 0,3 / (1 − 0,5)
    assert im.acumulado([1.0, 1.0]) == pytest.approx(2.01)


def test_caminhos_focus_e_casa():
    b = im.mensal(_series())
    o = b.index[-1]
    meses = [o + k for k in range(1, 4)]
    f = pd.DataFrame({"Indicador": ["Câmbio", "IPCA"], "DataReferencia": [o.year + 1, o.year + 1], "Mediana": [6.0, 4.0]})
    dic, ipca, fx = im.caminhos(b, f, meses)
    assert fx[-1] > fx[0] - 1e-9 and len(dic) == 3
    casa = {"trimestres_proj": [str((o + k).asfreq("Q")) for k in (3, 6)], "projecao": {"S": [6.0, 6.0], "DLA_CPI": [4.0, 4.0]}}
    dic, ipca, fx = im.caminhos_casa(b, casa, meses)
    assert ipca[0] == pytest.approx((1.04 ** (1 / 12) - 1) * 100)


def test_avaliacao_bate_passeio():
    b = im.mensal(_series())
    av = im.avaliar(b, inicio="2012-01")
    assert av["n"] > 50 and av["ponte"] < av["passeio"]

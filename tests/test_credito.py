"""Testes do satélite de crédito e condições financeiras (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from satelites.credito import credito_modelo as cm
from satelites.credito import ponte


def _series(beta=0.6, n=180, seed=1):
    """Séries mensais sintéticas: spread repassa a Selic com coeficiente beta."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2011-01-01", periods=n, freq="MS")
    t = np.arange(n)
    selic = 10 + 4 * np.sin(2 * np.pi * t / 70)
    spr = 20 + beta * (selic - 10) + rng.normal(0, 0.05, n)
    return {"spread": pd.Series(spr, idx), "icc": pd.Series(spr + 3, idx), "conc": pd.Series(5e5 * np.exp(0.005 * t), idx),
            "inad": pd.Series(3 + 0.2 * (selic - 10), idx), "cred_pib": pd.Series(45 + 0.05 * t, idx), "selic": pd.Series(selic, idx),
            "ipca": pd.Series(0.35, idx), "ibc": pd.Series(100 * np.exp(0.002 * t + 0.01 * np.sin(2 * np.pi * t / 60)), idx)}


def test_repasse_recupera_coeficiente():
    b = cm.trimestral(_series(beta=0.6))
    beta = cm.repasse(b, 4)
    assert beta[1] == pytest.approx(0.6, abs=0.05) and beta[4] == pytest.approx(0.6, abs=0.05)
    sp = cm.projetar_spread(b, np.full(4, float(b["selic"].dropna().iloc[-1]) + 2.0), beta)
    s0 = float(b["spr"].dropna().iloc[-1])
    assert sp.iloc[-1] == pytest.approx(s0 + 2 * beta[4], abs=0.2)
    av = cm.avaliar_spread(b, horizontes=(1, 4), inicio="2016Q1")
    assert av[4]["modelo"] < av[4]["passeio"]


def test_icf_sinal_e_decomposicao():
    b = cm.trimestral(_series())
    I, info = cm.icf(b)
    assert info["pesos"]["spr"] > 0
    assert sum(abs(v) for v in info["pesos"].values()) == pytest.approx(1.0)
    assert np.allclose(I["icf"], I["icf_selic"] + I["icf_alem"])
    assert I["icf"].corr(b["spr"].reindex(I.index)) > 0


def test_selic_focus_interpola():
    f = pd.DataFrame({"DataReferencia": [2026, 2027], "Mediana": [14.0, 12.0]})
    tri = [pd.Period(q, "Q") for q in ("2026Q4", "2027Q2", "2027Q4", "2028Q4")]
    s = cm.selic_focus(f, tri, (pd.Period("2026Q3", "Q"), 15.0))
    assert s[0] == pytest.approx(14.0) and s[1] == pytest.approx(13.0) and s[2] == pytest.approx(12.0) and s[3] == pytest.approx(12.0)


def test_ponte_spread():
    sp = pd.Series([20.0, 19.5], index=pd.PeriodIndex(["2027Q1", "2027Q2"], freq="Q"))
    s = ponte.sugestoes(sp, {1: {"modelo": 0.5}, 2: {"modelo": 1.0}}, "10/2026", "independente")
    assert [x["var"] for x in s] == ["SPR", "SPR"]
    assert s[0]["banda"][0] == pytest.approx(20 - 1.645 * 0.5)

"""Testes do satélite fiscal e do bloco de contas fiscais (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from blocos import contas_fiscais
from satelites.fiscal import fiscal_modelo as fm
from satelites.fiscal import ponte


def _series(c=0.4, n=240, seed=0):
    """Séries mensais sintéticas: primário = estrutural + c × hiato."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2005-01-01", periods=n, freq="MS")
    t = np.arange(n)
    ciclo = 2.0 * np.sin(2 * np.pi * t / 60)                  # hiato em %
    ibc = 100 * np.exp((0.002 * t + ciclo / 100))
    estr = 1.0 + 0.3 * np.sin(2 * np.pi * t / 200)
    # o fluxo de 12 meses responde ao hiato médio do ano
    h12 = pd.Series(ciclo).rolling(12, min_periods=1).mean().values
    prim = estr + c * h12 + rng.normal(0, 0.02, n)
    return {
        "nfsp_prim": pd.Series(-prim, idx), "nfsp_prim_gc": pd.Series(-prim + 0.1, idx),
        "nfsp_nom": pd.Series(-prim + 6.0, idx), "dbgg": pd.Series(70 + 0.02 * t, idx),
        "ibc": pd.Series(ibc, idx), "selic": pd.Series(10.0, idx), "ipca": pd.Series(0.33, idx),
    }


PREM = {"meta_gc": {2026: 0.25, 2027: 0.5}, "tolerancia": 0.25, "efetivo_gc": {2026: -0.4, 2027: 0.0, 2028: 0.6},
        "efetivo_regionais": {2026: 0.2, 2027: 0.0, 2028: 0.0}, "dbgg": {2026: 84.0}, "fonte": "teste", "data": "2026-04-15"}


def test_ciclo_recupera_elasticidade():
    b = fm.trimestral(_series(c=0.4))
    c = fm.ciclo(b)
    assert c["c"] == pytest.approx(0.4, abs=0.12)
    est = fm.estrutural(b, c["c"])
    assert est["impulso"].dropna().abs().max() < 1.0


def test_ancora_interpola_entre_quartos_trimestres():
    tri = [pd.Period(q, "Q") for q in ("2026Q4", "2027Q2", "2027Q4", "2029Q4")]
    a = fm.ancora(PREM, tri)
    assert a[0] == pytest.approx(-0.2)
    assert a[1] == pytest.approx(-0.1, abs=0.01)
    assert a[2] == pytest.approx(0.0)
    assert a[3] == pytest.approx(0.6)        # depois do último ano, constante


def test_projecao_converge_para_a_ancora():
    b = fm.trimestral(_series())
    est = fm.estrutural(b, 0.0)
    pr = fm.projetar(b, est, 0.0, PREM, np.zeros(8), lam=0.5)
    s0 = float(est["estrutural"].dropna().iloc[-1])
    assert np.allclose(pr["inercia"], s0)
    d_ini = abs(pr["ancora"].iloc[0] - s0)
    assert abs(pr["central"].iloc[-1] - pr["ancora"].iloc[-1]) < d_ini
    pr1 = fm.projetar(b, est, 0.0, PREM, np.zeros(8), lam=1.0)
    assert np.allclose(pr1["central"], pr1["ancora"])
    pr2 = fm.projetar(b, est, 0.0, PREM, np.zeros(8), lam=0.5, p0=s0 + 1.0)
    assert pr2["inercia"].iloc[0] == pytest.approx(s0 + 1.0)


def test_divida_r_menos_g():
    b = fm.trimestral(_series())
    d0 = float(b["d"].dropna().iloc[-1])
    # r = g e primário zero: dívida parada; superávit de 4% do PIB: cai 1 p.p. por trimestre
    d = fm.divida(b, [0.0] * 4, [5.0] * 4, [2.0] * 4, [3.0] * 4, 0.0)
    assert np.allclose(d, d0)
    d = fm.divida(b, [4.0] * 4, [5.0] * 4, [2.0] * 4, [3.0] * 4, 0.0)
    assert d[-1] == pytest.approx(d0 - 4.0)


def test_premissas_focus_e_casa():
    tri = [pd.Period("2026Q4", "Q"), pd.Period("2027Q1", "Q"), pd.Period("2031Q1", "Q")]
    f = pd.DataFrame({"Indicador": ["Selic", "Selic", "IPCA", "PIB Total"], "DataReferencia": [2027, 2028, 2026, 2026],
                      "Mediana": [12.0, 10.0, 4.5, 2.0]})
    i, pi, g = fm.premissas_macro(tri, f, ultimo={"i": 14.0, "pi": 4.0, "g": 1.0})
    assert list(i) == [14.0, 12.0, 10.0]     # 2026 sem mediana: último observado; depois de 2028, a última
    casa = {"trimestres_proj": ["2026Q4", "2027Q1"], "projecao": {"RS": [13.0, 12.0], "D4L_CPI": [4.0, 3.8], "D4L_GDP": [1.5, 1.8]}}
    i, pi, g = fm.premissas_macro(tri[:2], casa=casa)
    assert list(i) == [13.0, 12.0] and list(g) == [1.5, 1.8]


def test_ponte_banda():
    proj = pd.DataFrame({"central": [0.1, 0.2]}, index=pd.PeriodIndex(["2027Q1", "2027Q2"], freq="Q"))
    s = ponte.sugestoes(proj, {1: {"inercia": 0.5}, 2: {"inercia": 1.0}}, "10/2026", "independente")
    assert [x["var"] for x in s] == ["PRIM_T", "PRIM_T"]
    assert s[1]["banda"][1] - s[1]["banda"][0] == pytest.approx(2 * 1.645, abs=1e-6)


def test_contas_fiscais():
    s = _series()
    ins = contas_fiscais.montar_insumos(s["nfsp_nom"], s["nfsp_prim"], s["dbgg"], s["selic"], {2027: 0.5})
    assert ins["k"] > 0
    th = [str(q) for q in pd.period_range("2025Q1", "2026Q4", freq="Q")]
    tp = [str(q) for q in pd.period_range("2027Q1", "2028Q4", freq="Q")]
    hist = {"PRIM_T": [0.0] * 8, "DIV": [80.0] * 8, "RS": [10.0] * 8}
    proj = {"PRIM_T": [1.0] * 8, "DIV": [80.0] * 8, "RS": [10.0] * 8}
    out = contas_fiscais.projetar(ins, th, tp, hist, proj, [{"ano": 2027, "pib_nominal": 15000.0}])
    a = out["anual"][0]
    assert a["ano"] == 2027 and a["meta_gc"] == 0.5
    assert a["juros"] == pytest.approx(ins["k"] * 80 * 10 / 100, abs=1e-3)
    assert a["nominal"] == pytest.approx(1.0 - a["juros"], abs=1e-3)
    assert a["primario_rs"] == pytest.approx(150.0)
    assert contas_fiscais.projetar(ins, th, tp, {"RS": [1] * 8}, {"RS": [1] * 8}) == {}

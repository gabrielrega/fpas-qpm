"""Testes do satélite de curva e do bloco de juros de mercado (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from blocos import juros_mercado
from satelites.curva import curva_modelo as cv


def _td(fatores=(12.0, -2.0, 1.0), meses=30):
    linhas = []
    for k, d in enumerate(pd.date_range("2024-01-31", periods=meses, freq="ME")):
        f = np.array(fatores) + np.array([0.02 * k, 0.0, 0.0])
        for anos in (0.5, 1, 2, 3, 5, 7, 10):
            tau = anos
            linhas.append({"data": d, "tipo": "LTN", "vencimento": d + pd.Timedelta(days=round(365.25 * tau)),
                           "taxa": float(cv.cargas([tau])[0] @ f)})
    return pd.DataFrame(linhas)


def test_nelson_siegel_recupera_fatores():
    F = cv.ajustar(_td(), ("LTN",))
    assert F["nivel"].iloc[0] == pytest.approx(12.0, abs=0.02)
    assert F["inclinacao"].iloc[0] == pytest.approx(-2.0, abs=0.05)
    assert F["erro"].max() < 0.01
    y = cv.taxas(F, (1, 5))
    assert list(y.columns) == ["1a", "5a"]


def test_selic_esperada_e_premio():
    f = pd.DataFrame({"Indicador": ["Selic", "Selic"], "Data": pd.to_datetime(["2026-12-10"] * 2),
                      "DataReferencia": [2027, 2028], "Mediana": [12.0, 12.0]})
    selic = pd.Series([15.0], index=pd.to_datetime(["2026-12-01"]))
    e = cv.selic_esperada(f, selic, pd.Period("2026-12", "M"), 1)
    assert e == pytest.approx(np.mean(15 - 3 * np.arange(1, 13) / 12))
    pre = pd.DataFrame({"1a": [13.0]}, index=pd.PeriodIndex(["2026-12"], freq="M"))
    P = cv.premios(pre, f, selic, prazos=(1,))
    assert P["premio_1a"].iloc[0] == pytest.approx(13.0 - e)


def test_implicita():
    assert cv.implicita(10.0, 5.0) == pytest.approx((1.10 / 1.05 - 1) * 100)


def test_juros_mercado_volta_premio_a_media():
    ins = {"premio": {"1a": 1.0, "2a": 2.0, "5a": 3.0}, "premio_medio": {"1a": 0.0, "2a": 1.0, "5a": 2.0}, "mes": "2026-12"}
    tp = [str(q) for q in pd.period_range("2027Q1", "2030Q4", freq="Q")]
    proj = {"RS": [10.0] * len(tp), "D4L_CPI": [4.0] * len(tp)}
    out = juros_mercado.projetar(ins, tp, proj)["anual"]
    assert out[0]["ano"] == 2027
    assert out[0]["pre_1a"] == pytest.approx(10.0 + 1.0 * juros_mercado.RHO ** 4, abs=0.01)
    assert out[-1]["pre_5a"] < out[0]["pre_5a"]
    assert juros_mercado.projetar(None, tp, proj) == {}

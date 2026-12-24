"""Testes dos satélites de hiato, recessão e economia global (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from satelites.hiato import hiato_modelo as hm
from satelites.mundo import mundo_modelo as mm
from satelites.recessao import recessao_modelo as rm


def test_hp_preserva_tendencia_linear():
    y = np.arange(40, dtype=float) * 0.5
    assert np.allclose(hm.hp(y), y, atol=1e-6)
    ciclo = np.sin(np.arange(80) / 3)
    assert np.std(ciclo - hm.hp(ciclo + np.arange(80) * 0.2) + np.arange(80) * 0.2) < np.std(ciclo)


def test_medidas_do_hiato_com_a_base_da_vintage():
    from pathlib import Path
    vs = sorted(Path(__file__).resolve().parent.parent.glob("vintages/*/base.csv"))
    b = hm.ler_base(vs[-1])
    F = hm.medidas(b)
    assert list(F.columns) == [k for k in hm.MEDIDAS if k != "funcao"]      # sem capital e ocupação
    assert F.iloc[-1].notna().all() and F.abs().max().max() < 15
    assert np.corrcoef(F["hp"].dropna(), F.loc[F["hp"].notna(), "qpm"])[0, 1] > 0.3


def test_alvo_de_recessao():
    idx = pd.period_range("2013Q1", "2017Q4", freq="Q")
    y1 = rm.alvo(idx, 1)
    assert y1[pd.Period("2014Q1", freq="Q")] == 1 and y1[pd.Period("2013Q4", freq="Q")] == 0
    y4 = rm.alvo(idx, 4)
    assert y4[pd.Period("2013Q2", freq="Q")] == 1 and y4[pd.Period("2016Q4", freq="Q")] == 0
    assert np.isnan(rm.alvo(pd.period_range("2026Q2", "2026Q3", freq="Q"), 4)).all()


def test_logit_de_recessao_sintetico():
    idx = pd.period_range("1999Q1", "2026Q3", freq="Q")
    r = rm.em_recessao(idx).fillna(0)
    rng = np.random.default_rng(0)
    conf = pd.Series(-15 * r.shift(-1).fillna(0).values + rng.normal(0, 3, len(idx)), index=idx)
    X = pd.DataFrame({"pib": -3 * r.values + rng.normal(0, 1, len(idx)), "confianca": conf, "dselic": 0.0}, index=idx)
    a = rm.avaliar(X, 1)
    assert a["brier"] < a["brier_freq"]
    at = rm.atual(X, 1)
    assert 0 <= at["prob"] <= 1 and at["coef"]["confianca"] < 0


def test_recentes_area_do_euro():
    q = pd.date_range("2024-01-01", periods=8, freq="QS")
    m = pd.date_range("2024-01-01", periods=24, freq="MS")
    s = {"pib_ea": pd.Series(100 * 1.01 ** np.arange(8), index=q), "hicp_ea": pd.Series(100 * 1.002 ** np.arange(24), index=m),
         "deposito_bce": pd.Series([2.0, 2.0], index=pd.to_datetime(["2026-12-01", "2026-12-15"]))}
    r = mm.recentes(s)
    assert r["pib"]["anual"] == pytest.approx(100 * (1.01 ** 4 - 1))
    assert r["hicp"]["doze_meses"] == pytest.approx(100 * (1.002 ** 12 - 1)) and r["deposito"]["taxa"] == 2.0


def test_assinatura_do_hiato_ignora_ruido():
    from satelites.hiato import rodar
    b = pd.DataFrame({"L_GDP": [100.123456789, 101.0]})
    assert rodar.assinar(b) == rodar.assinar(b * (1 + 1e-13)) != rodar.assinar(b * 1.001)

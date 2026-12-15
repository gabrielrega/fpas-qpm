"""Testes do satélite Copom (sem rede, com dados sintéticos)."""
import numpy as np
import pandas as pd
import pytest

from satelites.copom import copom_modelo as cm
from satelites.copom import ponte


def _amostra(n=120, semente=1):
    rng = np.random.default_rng(semente)
    exp = rng.normal(0.5, 1.0, n); jr = rng.normal(6, 2, n); at = rng.normal(2, 2, n)
    dprev = np.zeros(n); delta = np.zeros(n)
    for i in range(n):
        dprev[i] = delta[i - 1] if i else 0.0
        z = 0.8 * exp[i] - 0.5 * (jr[i] - 6) + 0.2 * at[i] - 1.5 * dprev[i] + rng.normal()
        mud = cm.CATEGORIAS[int(np.digitize(z, [-1.5, -0.5, 0.5, 1.5]))]
        delta[i] = np.clip(dprev[i] + mud, -1.0, 1.0)
    df = pd.DataFrame({"reuniao": [f"R{i % 8 + 1}/{2006 + i // 8}" for i in range(n)],
                       "data": pd.date_range("2006-01-20", periods=n, freq="45D"),
                       "exp_gap": exp, "juro_real": jr, "ativ": at, "dprev": dprev, "delta": delta,
                       "meta_antes": 10.0, "meta_depois": 10.0 + delta, "focus": np.nan})
    df["ritmo"] = df["delta"] - df["dprev"]
    df["cat"] = cm.categoria(df["ritmo"])
    return df


def test_categoria():
    assert list(cm.categoria([-1.0, -0.25, 0.0, 0.3, 0.75])) == [0, 1, 2, 3, 4]


def test_probit_recupera_sinais():
    m = cm.Probit(_amostra(400))
    coef = dict(zip(cm.REGRESSORES, m.beta))
    assert coef["exp_gap"] > 0 and coef["juro_real"] < 0 and coef["dprev"] < 0
    p = m.probabilidades(np.zeros((3, len(cm.REGRESSORES))) + m.media)
    assert np.allclose(p.sum(1), 1)


def test_simular_consistente():
    m = cm.Probit(_amostra(200))
    x0 = {"exp_gap": 0.5, "juro_real": 6.0, "ativ": 2.0, "dprev": 0.0}
    s = cm.simular(m, x0, 12.0, 6.0, n=6, sims=500)
    assert s["metas"].shape == (500, 6)
    assert np.allclose(np.cumsum(s["decisoes"], 1) + 12.0, s["metas"])
    assert sum(s["prob_primeira"].values()) == pytest.approx(1)
    # cenário condicionado com expectativa muito acima da meta: mais altas
    alto = cm.simular(m, x0, 12.0, 6.0, n=6, sims=500, cenario=[{"exp_gap": 4.0, "ativ": 2.0}] * 6)
    assert alto["metas"][:, -1].mean() > s["metas"][:, -1].mean()


def test_media_trimestral_e_ponte():
    hist = pd.Series(10.0, index=pd.date_range("2026-01-01", "2026-12-15"))
    datas = [pd.Timestamp("2027-02-14")]
    metas = np.array([[11.0], [9.0]])
    m = cm.media_trimestral(datas, metas, hist, ["2026Q4", "2027Q1"], spread=0.0)
    assert np.allclose(m[:, 0], 10.0)
    dias_antes = (pd.Timestamp("2027-02-15") - pd.Timestamp("2027-01-01")).days
    assert m[0, 1] == pytest.approx((dias_antes * 10 + (90 - dias_antes) * 11) / 90)
    sug = ponte.sugestoes(["2026Q4", "2027Q1"], m, "R8/2026", "independente")
    assert sug[0]["banda"][0] == sug[0]["banda"][1] == 10.0 and sug[0]["detalhe"] == "decidida"
    assert sug[1]["var"] == "RS"

"""Testes do satélite de câmbio (sem rede, dados sintéticos)."""
import numpy as np
import pandas as pd
import pytest

from satelites.cambio import cambio_modelo as cm
from satelites.cambio import ponte


def test_casar_colunas_respeita_sinais():
    rng = np.random.default_rng(0)
    S = cm.matriz_sinais()
    achou = 0
    for _ in range(300):
        P = cm.casar_colunas(np.linalg.cholesky(np.eye(6)) @ cm.rotacao(rng, 6), S)
        if P is None:
            continue
        achou += 1
        r = ~np.isnan(S)
        assert np.all(np.sign(P[r]) == S[r])
    assert achou > 0


def test_decomposicao_fecha_e_recupera_choque():
    rng = np.random.default_rng(1)
    S = cm.matriz_sinais()
    while True:
        P = cm.casar_colunas(cm.rotacao(rng, 6), S)
        if P is not None:
            break
    T = 800
    U = rng.standard_normal((T, 6))
    U[-20:, 0] += 3.0                      # sequência de choques de risco doméstico no fim
    pn = pd.DataFrame(U @ P.T, index=pd.bdate_range("2020-01-01", periods=T), columns=list(cm.VARIAVEIS))
    jan = {"fim": (pn.index[-21], pn.index[-1])}
    r = cm.estimar(pn, draws=60, janelas=jan)
    assert np.abs(r["hd"].sum(2) + r["drift"] - r["Y"]).max() < 1e-9
    res = cm.resumo_janela(r, *jan["fim"])
    # identificação só por sinais: o risco doméstico deprecia o real (brl < 0) e
    # leva a maior parte do movimento junto com os choques que dividem os sinais
    assert res["risco_dom"] < 0
    assert res["risco_dom"] < res["mp_dom"] and res["risco_dom"] < res["tot"]
    assert r["janelas"]["fim"]["brl"].shape == (60, 6)


def test_termos_de_troca_e_saltos():
    cal = pd.bdate_range("2024-01-01", periods=5)
    commod = {"BZ=F": pd.Series([100, 110, 110, 200, 200.0], index=cal), "HO=F": pd.Series([50.0] * 5, index=cal)}
    tt = cm.termos_de_troca(commod, cal, {"exportacao": {"BZ=F": 1.0}, "importacao": {"HO=F": 1.0}})
    assert tt[1] == pytest.approx(100 * np.log(1.1))
    assert tt[3] == 0.0                    # salto de rolagem (> 25%) zerado


def test_cambio_trimestre():
    d = pd.bdate_range("2026-01-01", "2026-12-14")
    ptax = pd.Series(5.0, index=d)
    c = ponte.cambio_trimestre(ptax, "2026Q4")
    assert c["media"] == pytest.approx(5.0)
    assert c["banda"][0] == pytest.approx(5.0) and c["dias_obs"] < c["dias_total"]
    assert ponte.cambio_trimestre(ptax, "2026Q3") is None


# ------------------------------------------------------- opções de projeção
from satelites.cambio import projecao as pj  # noqa: E402


def _painel(n=92, seed=0):
    """Painel sintético: câmbio real cointegrado com os fundamentos."""
    rng = np.random.default_rng(seed)
    idx = pd.period_range("2004Q1", periods=n, freq="Q")
    X = pd.DataFrame({c: np.cumsum(rng.normal(0, 1, n)) for c in pj.FUNDAMENTOS}, index=idx)
    beta = {"tot": -0.5, "prod": -2.0, "nfa": 0.3, "rdif": -1.0}
    u = np.zeros(n)
    for t in range(1, n):
        u[t] = 0.7 * u[t - 1] + rng.normal(0, 1)
    z = 3 + X @ pd.Series(beta) + u
    F = X.assign(z=z, ls=150 + z, dpi=2.0)
    return F, beta


def test_beer_recupera_coeficientes_e_volta_ao_equilibrio():
    F, beta = _painel()
    aj = pj.ajustar_beer(F)
    for c, b in beta.items():
        assert aj["beta"][c] == pytest.approx(b, abs=0.25)
    assert -1 < aj["alfa"] < 0 and aj["meia_vida"] > 0
    z = pj.trajetoria_beer(aj, 10.0, 0.0, 0.0, 40)
    assert abs(z[-1]) < abs(z[0]) < 10.0


def test_a_termo_paridade_coberta():
    assert pj.a_termo(100.0, [10.0], [10.0], [1.0])[0] == pytest.approx(100.0)
    f = pj.a_termo(100.0, [14.0, 14.0], [4.0, 4.0], [0.5, 1.0])
    assert f[1] - 100 == pytest.approx(100 * (np.log(1.14) - np.log(1.04)))
    assert f[1] - 100 == pytest.approx(2 * (f[0] - 100))
    assert pj.juro_us({0.25: 4.0, 1.0: 5.0}, [0.1, 0.625, 3.0]) == pytest.approx([4.0, 4.5, 5.0])


def test_caminhos_consistentes():
    F, _ = _painel()
    aj = pj.ajustar_beer(F)
    o = F.index[-1]
    fat = pd.Series({"nivel": 10.0, "inclinacao": 0.0, "curvatura": 0.0})
    d0 = o.end_time.normalize()
    c = pj.caminhos(F, aj, o, float(F["ls"].iloc[-1]), d0, fat, {0.25: 10.0, 3.0: 10.0})
    assert list(c["trimestres"]) == list(pd.period_range(o + 1, periods=pj.H, freq="Q"))
    assert np.allclose(c["passeio"], F["ls"].iloc[-1]) and np.allclose(c["termo"], F["ls"].iloc[-1])
    assert np.allclose(c["comb"], (c["passeio"] + c["termo"] + c["beer"]) / 3)
    assert np.all(np.diff(c["tau"]) > 0)


def test_sugestoes_das_opcoes():
    F, _ = _painel()
    aj = pj.ajustar_beer(F)
    fat = pd.Series({"nivel": 12.0, "inclinacao": -1.0, "curvatura": 0.0})
    o = F.index[-1]
    c = pj.caminhos(F, aj, o, 160.0, o.end_time.normalize(), fat, {0.25: 4.0, 3.0: 4.0})
    c.update({"ajuste": aj, "curva_br": "2026-12", "ultimo_tri": str(o), "beer_banda": (c["beer_nivel"] - 1, c["beer_nivel"] + 1)})
    av = {"tabela": [[4, 10.0, 9.0, 8.0, 7.0, 0.5, 0.5, 0.5]]}
    s = ponte.sugestoes_opcoes(c, av, "31/12/2026")
    assert {t["opcao"] for t in s} == set(pj.OPCOES.values())
    assert sum(t["var"] == "S" for t in s) == len(pj.OPCOES) * pj.H
    lz = [t for t in s if t["var"] == "L_Z_BAR"]
    assert len(lz) == 1 and lz[0]["opcao"] == "BEER" and lz[0]["trimestre"] == str(o + 1)
    assert all(t["valor"] > 0 for t in s if t["var"] == "S")

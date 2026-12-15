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

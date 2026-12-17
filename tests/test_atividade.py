"""Testes do satélite de atividade de alta frequência (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from satelites.atividade import atividade_modelo as am


def test_dias_uteis_feriados():
    du = am.dias_uteis("2026-01-01", "2026-12-31")
    assert du["2026-04-01"] == 20     # Sexta-Feira Santa (3/4) e Tiradentes (21/4)
    assert du["2026-02-01"] == 18     # carnaval: 16 e 17/2
    assert du.sum() == pytest.approx(250, abs=3)
    assert am._pascoa(2026).isoformat() == "2026-04-05"


def _painel(n=240, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2005-01-01", periods=n, freq="MS")
    diesel = rng.normal(2, 3, n)
    veic = rng.normal(2, 8, n)
    ibc = np.zeros(n)
    for t in range(1, n):
        ibc[t] = 0.5 + 0.4 * ibc[t - 1] + 0.3 * diesel[t] + 0.05 * veic[t] + rng.normal(0, 0.5)
    X = pd.DataFrame({"ibc": ibc, "diesel": diesel, "veiculos": veic, "emplacamentos": rng.normal(0, 5, n),
                      "otto": rng.normal(0, 2, n), "carga": rng.normal(0, 2, n), "du": rng.normal(0, 3, n)}, index=idx)
    return X


def test_ponte_e_nowcast_usam_os_indicadores_disponiveis():
    X = _painel()
    r = am.ponte(X, 1, ["diesel", "veiculos"], X.index[-1])
    assert r.params["diesel"] == pytest.approx(0.3, abs=0.05)
    X.loc[X.index[-1], "ibc"] = np.nan
    X.loc[X.index[-1], "diesel"] = np.nan
    nc = am.nowcast(X)
    assert len(nc) == 1 and nc[0]["modelo"] == "veículos e emplacamentos" and nc[0]["h"] == 1
    assert am.nivel_disponivel(X, X.index[-2])[0] == "diesel e veículos"


def test_avaliacao_bate_o_passeio_e_difusao():
    X = _painel()
    X.index = pd.date_range("2004-01-01", periods=len(X), freq="MS")
    av = am.avaliar(X)
    melhor = [l for l in av if l[1] == "diesel e veículos"]
    assert all(e < r for _, _, e, r, _, _ in melhor)
    d = am.difusao(X)
    assert d.dropna().between(0, 100).all()


def test_carga_semanal():
    d = pd.date_range("2024-01-01", "2026-06-30", freq="D")
    cd = pd.Series(100.0 * 1.05 ** ((d - d[0]).days / 365), index=d)
    s = am.carga_semanal(cd)
    assert s.iloc[-1] == pytest.approx(5.0, abs=0.3)

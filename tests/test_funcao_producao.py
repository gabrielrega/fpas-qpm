"""Testes do potencial pela função de produção (ADR 0084), sem rede."""
import numpy as np
import pandas as pd
import pytest

from analises import estimacao_conjunta as EC
from qpm import fatores, motor
from qpm import modelo as M


@pytest.fixture(scope="module")
def sol():
    return motor.resolver(motor.ler_modelo())


def _resposta(sol, choque, n=400):
    m = sol.modelo
    e = np.zeros(len(m.choques)); e[m.choques.index(choque)] = 1.0
    x, out = sol.Q @ e, []
    for _ in range(n):
        out.append(x); x = sol.P @ x
    return m, np.array(out)


def test_longo_prazo_segue_o_crescimento_de_equilibrio(sol):
    """Produtividade, capital e trabalho de longo prazo somam g_ss."""
    m, P = sol.modelo, M.PARAMETROS
    x = np.zeros(len(m.variaveis))
    for _ in range(3000):
        x = sol.c + sol.P @ x
    assert x[m.idx("DLA_GDP_BAR")] == pytest.approx(P["g_ss"], abs=1e-3)
    assert x[m.idx("DLA_FT_BAR")] == pytest.approx(P["gft_ss"], abs=1e-3)
    assert x[m.idx("L_GDP_GAP")] == pytest.approx(0, abs=1e-3)


def test_desemprego_neutro_menor_eleva_o_potencial(sol):
    # o capital e o prêmio de risco (pela dívida sobre o PIB) reagem só na segunda ordem
    m, r = _resposta(sol, "SHK_UNR_BAR", 8)
    P = M.PARAMETROS
    assert np.allclose(r[:, m.idx("L_GDP_BAR")], -(1 - P["alfa"]) * P["lam_u"] * r[:, m.idx("UNR_BAR")], atol=5e-3)
    assert np.allclose(r[:, m.idx("L_GDP_GAP")], 0, atol=2e-2)


def test_choque_de_trabalho_e_capital_movem_o_potencial(sol):
    P = M.PARAMETROS
    for c, peso in (("SHK_DLA_CAP", P["alfa"]), ("SHK_DLA_FT_BAR", 1 - P["alfa"]), ("SHK_DLA_GDP_BAR", 1.0)):
        m, r = _resposta(sol, c, 1)
        assert r[0, m.idx("DLA_GDP_BAR")] == pytest.approx(peso, abs=1e-6)


def test_observaveis_dos_fatores():
    q = pd.period_range("1996Q1", "2026Q3", freq="Q").to_timestamp()
    mes = pd.date_range("2012-03-01", "2026-09-01", freq="MS")
    b = {"fbcf": pd.Series(100.0, index=q), "pib": pd.Series(100.0, index=q), "ocupados": pd.Series(90000.0, index=mes)}
    u = pd.Series(10.0, index=pd.period_range("2004Q1", "2026Q3", freq="Q"))
    f = fatores.observaveis(b, u)
    assert f["L_FT"].dropna().index[0] == pd.Period("2012Q2", freq="Q")      # a PNAD começa em março
    assert f["L_FT"].iloc[-1] == pytest.approx(100 * np.log(100000), abs=1e-6)
    assert np.isfinite(f["DLA_CAP"].iloc[-1])


def test_pandemia_fora_da_estimacao():
    q = pd.period_range("2019Q4", "2021Q3", freq="Q")
    b = pd.DataFrame(1.0, index=q, columns=M.OBSERVAVEIS)
    s = EC.sem_pandemia(b)
    assert s.loc["2020Q1":"2021Q2", EC.MASCARA].isna().all().all()
    assert s.drop(columns=EC.MASCARA).notna().all().all() and s.iloc[[0, -1]].notna().all().all() and b.notna().all().all()


def test_tune_do_desemprego_neutro_reduz_o_hiato(sol):
    """Com o PIB do trimestre fixado, o neutro menor vira potencial e tira hiato (ADR 0085)."""
    m, P = sol.modelo, M.PARAMETROS
    iu, ig = (m.choques.index(c) for c in ("SHK_UNR_BAR", "SHK_L_GDP_GAP"))
    assert M.TUNAVEIS["UNR_BAR"]["choque"] == "SHK_UNR_BAR"
    A = sol.Q[np.ix_([m.idx("UNR_BAR"), m.idx("L_GDP")], [iu, ig])]
    e = np.zeros(len(m.choques)); e[[iu, ig]] = np.linalg.solve(A, [-1.0, 0.0])
    x = sol.Q @ e
    assert x[m.idx("L_GDP_GAP")] == pytest.approx(-(1 - P["alfa"]) * P["lam_u"], abs=1e-2)

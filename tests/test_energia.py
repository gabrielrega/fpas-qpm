"""Testes da Fase 6: bloco de petróleo no QPM, satélites de energia e energia a jusante (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from blocos import energia
from qpm import modelo as M
from qpm import motor
from satelites.combustiveis import combustiveis_modelo as cm
from satelites.eletricidade import eletricidade_modelo as em
from satelites.petroleo import petroleo_modelo as pm


def test_choque_de_petroleo_sobe_a_inflacao_nao_nucleo():
    sol = motor.resolver(motor.ler_modelo())
    m = sol.modelo
    choque = np.zeros(len(m.choques))
    choque[m.choques.index("SHK_DLA_POIL")] = 40.0
    x = sol.Q @ choque          # resposta no impacto (modelo linear)
    assert x[m.idx("DLA_POIL_R")] == pytest.approx(40.0, rel=1e-6)
    assert x[m.idx("DLA_CPIN")] > 0.5 * M.PARAMETROS["a_oil"] * 40
    assert x[m.idx("L_POIL")] == pytest.approx(10.0, rel=1e-6)


def test_tune_do_brent_em_dolares():
    sol = motor.resolver(motor.ler_modelo())
    linha, conv = motor.alvo_linha(sol, "L_POIL")
    assert linha == sol.modelo.idx("L_POIL") and conv(80.0) == pytest.approx(100 * np.log(80.0))
    assert motor.exibir("L_POIL", 100 * np.log(80.0)) == pytest.approx(80.0)


def _diario(ini="2004-01-01", fim="2026-12-15"):
    d = pd.bdate_range(ini, fim)
    return pd.Series(70 + 10 * np.sin(np.arange(len(d)) / 200), index=d)


def test_trajetoria_e_cenarios_do_brent():
    d = _diario()
    st = pd.Series(80.0, index=pd.period_range("2026-01", "2027-12", freq="M"))
    t = pm.trajetoria(st, d, pd.Period("2026Q4", freq="Q"))
    assert list(t.index.astype(str)) == ["2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4"]
    assert t.loc["2027Q1", "brent"] == pytest.approx(80.0) and t.loc["2026Q4", "meses_steo"] <= 1
    c = pm.cenarios(t, 0.15, pd.Period("2026Q4", freq="Q"))
    assert (c["baixo"] < c["base"]).all() and (c["alto"] > c["base"]).all()
    assert (c["alto"] / c["base"]).is_monotonic_increasing


def test_repasse_dos_combustiveis():
    meses = pd.period_range("2020-01", "2026-11", freq="M")
    rng = np.random.default_rng(1)
    oil = pd.Series(rng.normal(0, 8, len(meses)), index=meses)
    y = 0.2 + 0.1 * oil + 0.05 * oil.shift(1).fillna(0) + rng.normal(0, 0.3, len(meses))
    var = pd.DataFrame({"gasolina": y, "diesel": y, "glp": y})
    r = cm.ajustar(var, oil, "gasolina")
    assert r.params["o0"] == pytest.approx(0.1, abs=0.03) and r.params.drop("const").sum() == pytest.approx(0.15, abs=0.05)
    fut = pd.concat([oil, pd.Series(0.0, index=pd.period_range("2026-12", "2027-12", freq="M"))])
    p = cm.projetar(var, pd.DataFrame({"gasolina": 5.0, "diesel": 0.3, "glp": 1.2}, index=meses), fut, pd.Period("2027-12", freq="M"))
    assert len(p["meses"]) == 13 and p["gasolina"]["contrib"][5] == pytest.approx(0.05 * p["gasolina"]["var"][5])
    assert cm.acumulado(var, p, "gasolina", 2027) is not None


def test_painel_e_posicao_dos_reservatorios():
    d = pd.date_range("2014-01-01", "2026-12-15", freq="D")
    ear = pd.Series(50 + 20 * np.sin(2 * np.pi * d.dayofyear / 365), index=d)
    en = pd.Series(0.5, index=pd.period_range("2014-01", "2026-11", freq="M"))
    P = em.painel(ear, en, *em.bandeiras())
    assert {"y", "ear", "dband", "conhecida", "mes"} <= set(P.columns)
    pr = em.projetar(P)
    assert len(pr["meses"]) == 3 and pr["meses"][0] == "2026-12"
    pos = em.posicao(ear)
    assert 0 <= pos["percentil"] <= 100 and pos["minimo"] <= pos["media"] <= pos["maximo"]


def test_energia_a_jusante(tmp_path):
    meses = pd.date_range("2003-01-01", "2025-12-01", freq="MS")
    q = pd.period_range("2003Q1", "2025Q4", freq="Q")
    gq = np.where(np.arange(len(q)) % 7 == 0, 0.2, 0.7)
    base = pd.DataFrame({"L_GDP": np.cumsum(gq)}, index=[str(x) for x in q])
    pib_m = np.repeat(np.exp(base["L_GDP"].values / 100), 3)
    for arq, k in (("anp_diesel", 1.0), ("anp_otto", 0.5), ("ons_carga", 0.4)):
        pd.Series(1e6 * pib_m ** (1 + k), index=meses, name="valor").to_csv(tmp_path / f"{arq}.csv", index_label="data")
    ins = energia.insumos(base, cache=tmp_path, satelite=tmp_path / "nada.json")
    assert ins["diesel"]["coef"]["b"] == pytest.approx(2.0, abs=0.2) and ins["diesel"]["ultimo_ano"] == 2025
    r = energia.projetar(ins, [{"ano": 2026, "pib": 2.0}, {"ano": 2027, "pib": None}])
    assert r["anual"][0]["ano"] == 2026 and r["anual"][0]["diesel"] == pytest.approx(ins["diesel"]["coef"]["a"] + 2 * ins["diesel"]["coef"]["b"], abs=1e-3)

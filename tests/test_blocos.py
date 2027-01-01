"""Testes dos blocos a jusante de PIB nominal e trabalho (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from blocos import jusante, pib_nominal, trabalho
from qpm import modelo as M


def _insumos_pib():
    anos = pd.date_range("2010-01-01", "2025-01-01", freq="YS")
    real = pd.Series(2.0, index=anos)
    # deflator 5% a.a.: nominal cresce (1,02)(1,05)
    nom = pd.Series(1e12 * (1.02 * 1.05) ** np.arange(len(anos)), index=anos)
    meses = pd.date_range("2009-01-01", "2025-12-01", freq="MS")
    ipca = pd.Series((1.04 ** (1 / 12) - 1) * 100, index=meses)
    return pib_nominal.montar_insumos(nom, real, ipca)


def test_pib_nominal_insumos():
    ins = _insumos_pib()
    assert ins["ultimo_ano"] == 2025
    assert ins["spread"] == pytest.approx(1.0, abs=0.01)    # 5% − 4%
    assert ins["janela"] == [2016, 2025]


def test_pib_nominal_projecao():
    ins = _insumos_pib()
    tri = [f"{a}Q{k}" for a in range(2023, 2029) for k in range(1, 5)]
    dla = [4.0] * len(tri)
    anual = [{"ano": a, "pib": 2.5} for a in range(2024, 2029)]
    out = pib_nominal.projetar(ins, tri, {"DLA_CPI": dla}, anual)
    assert [l["ano"] for l in out] == [2026, 2027, 2028]
    l = out[0]
    assert l["ipca_medio"] == pytest.approx(4.0, abs=0.01)
    assert l["deflator"] == pytest.approx(5.0, abs=0.02)
    assert l["nominal"] == pytest.approx(((1.025 * 1.05) - 1) * 100, abs=0.02)
    ult = ins["historico"][-1]["pib_nominal"]
    assert l["pib_nominal"] == pytest.approx(ult * (1 + l["nominal"] / 100), abs=0.2)


def test_trabalho_parte_do_dado_e_segue_okun():
    tri = [f"{a}Q{k}" for a in range(2015, 2027) for k in range(1, 4 + 1)][:-1]   # até 2026Q3
    unr = list(np.linspace(12, 6, len(tri)))
    hiato = [0.0] * len(tri)
    ins = trabalho.insumos(tri, unr, hiato)
    assert ins["nairu"] == pytest.approx(unr[-1])
    proj = ["2026Q4"] + [f"{a}Q{k}" for a in range(2027, 2030) for k in range(1, 5)]
    # hiato zero: desemprego parado
    p0 = trabalho.projetar(ins, proj, [0.0] * len(proj))
    assert np.allclose(p0["trimestral"]["unr"], unr[-1])
    # hiato negativo: desemprego sobe, em direção a NAIRU + tau2·|h|/(1 − tau1), já percorrido 1 − tau1^n
    p1 = trabalho.projetar(ins, proj, [-1.0] * len(proj))
    u = np.array(p1["trimestral"]["unr"])
    assert np.all(np.diff(u) > 0)
    t1 = M.PARAMETROS["tau1"]
    lim = unr[-1] + M.PARAMETROS["tau2"] * (1 - t1 ** len(proj)) / (1 - t1)
    assert u[-1] == pytest.approx(lim, abs=1e-3)
    assert p1["anual"][0]["ano"] == 2026 and len(p1["anual"]) == 4


def test_jusante_calcular_sem_insumos():
    assert jusante.calcular({}, [], [], {}, {}, []) == {}


def test_trabalho_usa_satelite_no_comeco():
    tri = [f"{a}Q{k}" for a in range(2015, 2027) for k in range(1, 5)][:-1]   # até 2026Q3
    unr = [6.0] * len(tri)
    sat = {"2026Q3": 6.1, "2026Q4": 6.3, "2027Q1": 6.6, "2027Q2": 7.0}
    ins = trabalho.insumos(tri, unr, [0.0] * len(tri), satelite=sat)
    # emendado no nível da base e limitado a N_SATELITE trimestres
    assert ins["satelite"] == {"2026Q4": pytest.approx(6.2), "2027Q1": pytest.approx(6.5)}
    proj = ["2026Q4", "2027Q1", "2027Q2", "2027Q3"]
    p = trabalho.projetar(ins, proj, [0.0] * 4)
    u = p["trimestral"]["unr"]
    assert u[:2] == [pytest.approx(6.2), pytest.approx(6.5)]
    # depois do satélite, Okun a partir do hiato do desemprego implícito (6,5 − NAIRU 6,0): volta devagar
    assert 6.0 < u[3] < u[2] < 6.5
    assert u[2] == pytest.approx(6.0 + M.PARAMETROS["tau1"] * 0.5, abs=1e-3)
    # sem satélite, igual ao bloco anterior
    assert trabalho.insumos(tri, unr, [0.0] * len(tri))["satelite"] == {}


def test_inflacao_grupos_soma_o_bloco():
    from blocos import inflacao_grupos as IG
    meses = pd.date_range("2006-01-01", "2026-09-01", freq="MS")
    rng = np.random.default_rng(2)
    series = {g: pd.Series(0.3 + rng.normal(0, 0.2, len(meses)) + (0.1 if g == "serv" else 0), index=meses) for g in ["alim", "ind", "serv", "adm"]}
    ins = IG.insumos(series)
    assert ins["ultimo"] == "2026Q3" and 0 <= ins["nucleo"]["rho"] <= 0.95
    proj = ["2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4"]
    p = IG.projetar(ins, proj, {"DLA_CPIX": [4.0] * 5, "DLA_CPIN": [3.0] * 5})
    t = p["trimestral"]
    w = M.PESOS_GRUPOS
    for i in range(5):
        nuc = (w["ind"] * t["ind"][i] + w["serv"] * t["serv"][i]) / (w["ind"] + w["serv"])
        nn = (w["alim"] * t["alim"][i] + w["adm"] * t["adm"][i]) / (w["alim"] + w["adm"])
        assert nuc == pytest.approx(4.0, abs=1e-3) and nn == pytest.approx(3.0, abs=1e-3)
    assert [a["ano"] for a in p["anual"]] == [2026, 2027]


def test_demanda_oferta_recupera_elasticidade():
    from blocos import demanda_oferta as DO
    tri = pd.period_range("2003Q1", "2026Q3", freq="Q")
    rng = np.random.default_rng(3)
    g = rng.normal(2, 2, len(tri)); z = rng.normal(0, 5, len(tri)); y = rng.normal(0, 1, len(tri))
    hist = {"D4L_GDP": list(g), "L_Z_GAP": list(z), "L_GDP_RW_GAP": list(y)}
    dz = pd.Series(z).diff(4).to_numpy()
    niveis = {}
    for k, (_, _, regs) in DO.COMPONENTES.items():
        cres = 1.0 + 1.5 * g if "g" in regs else np.full(len(tri), 3.0)
        lv = np.full(len(tri), 100.0)
        for i in range(4, len(tri)):
            lv[i] = lv[i - 4] * (1 + cres[i] / 100)
        niveis[k] = lv
    nv = pd.DataFrame(niveis, index=tri)
    ins = DO.insumos(nv, [str(q) for q in tri], hist)
    assert ins["consumo"]["coef"]["g"] == pytest.approx(1.5, abs=1e-6)
    assert ins["agro"]["coef"]["const"] == pytest.approx(3.0, abs=1e-6)
    proj = [str(tri[-1] + k) for k in range(1, 9)]
    p = DO.projetar(ins, [str(q) for q in tri], proj, hist, {"D4L_GDP": [2.0] * 8, "L_Z_GAP": [0.0] * 8, "L_GDP_RW_GAP": [0.0] * 8})
    assert p["trimestral"]["consumo"][0] == pytest.approx(4.0, abs=1e-6)
    assert any(a["ano"] == 2027 for a in p["anual"])

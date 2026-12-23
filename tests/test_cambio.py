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


# ---------------------------------------------------------- Fase 7A (ADRs 0059 a 0063)
def _macro(o, n, **k):
    v = {"RS": 10.0, "PI12": 4.0, "RS_RW": 4.0, "PI12_RW": 2.0, "DLA_GDP": 2.0, "DLA_CPI_RW": 2.0, **k}
    return pd.DataFrame(v, index=pd.period_range(o + 1, periods=n, freq="Q"))


def test_trajetoria_beer_aceita_caminho():
    aj = {"alfa": -0.2, "phi": 0.1}
    a = pj.trajetoria_beer(aj, 5.0, 1.0, 0.5, 6)
    assert np.allclose(a, pj.trajetoria_beer(aj, 5.0, np.full(6, 1.0), 0.5, 6))
    assert pj.trajetoria_beer(aj, 5.0, np.linspace(1, 6, 6), 0.5, 6)[-1] > a[-1]


def test_fundamentos_projetados():
    F, _ = _painel()
    F = F.assign(nfa=-50.0, nfa_bruto=-50.0, rdif_bruto=4.0, rdif=4.0)
    o = F.index[-1]
    X = pj.fundamentos_projetados(F, o, _macro(o, 8), -4 * 0.5, 0.25, 0.25)
    assert X.index[0] == o and len(X) == 9
    assert np.allclose(X["prod"], X["prod"].iloc[0])              # PIB cresce o mesmo que ocupação + EUA
    assert np.allclose(X["rdif"], 4.0) and np.allclose(X["tot"], X["tot"].iloc[0])
    assert np.allclose(X["nfa"].iloc[1], -50 / 1.01 - 0.5)
    Y = pj.fundamentos_projetados(F, o, _macro(o, 8, RS=14.0), 0.0, 0.25, 0.25, ("rdif",))
    assert Y["rdif"].iloc[1] == pytest.approx(5.0) and Y["rdif"].iloc[-1] == pytest.approx(8.0)
    assert np.allclose(Y["nfa"], -50.0)


def test_condicionado_sem_sugestoes():
    from fpas import satelite as fs
    from satelites.cambio import condicionado as cd
    F, _ = _painel()
    F = F.assign(**{f"{c}_bruto": F[c] for c in pj.FUNDAMENTOS})
    o = F.index[-1]
    tri = [str(q) for q in pd.period_range(o + 1, periods=16, freq="Q")]
    casa = {"trimestres_proj": tri, "projecao": {k: [v] * 16 for k, v in
            {"RS": 12.0, "RS_RW": 4.0, "DLA_GDP": 2.0, "DLA_CPI_RW": 2.0, "D4L_CPI": 4.0, "S": 5.5}.items()}}
    m = cd.macro_da_casa(casa, o, 14)
    assert m.notna().all().all() and m["PI12"].iloc[-1] == pytest.approx(100 * np.log(1.04))
    with pytest.raises(ValueError):
        cd.macro_da_casa(casa, o - 1, 4)
    q0 = o + 1
    dias = pd.bdate_range(q0.start_time, periods=40)
    m_us = pd.date_range("2000-01-01", o.end_time, freq="MS")
    d = {"ocupados": pd.Series(100 * 1.001 ** np.arange(len(m_us)), index=m_us), "emprego_us": pd.Series(100.0, index=m_us),
         "pib_us": pd.Series(100 * 1.005 ** np.arange(len(m_us[::3])), index=m_us[::3])}
    tc = pd.Series(-2.0, index=pd.period_range(o + 1, periods=pj.H + 1, freq="Q"))
    R = cd.calcular(F, d, pd.Series(5.4, index=dias), casa, tc=tc)
    t = R["tabela"]
    assert list(t.index) == list(pd.period_range(q0 + 1, periods=pj.H, freq="Q"))
    assert np.allclose(t["beer"], R["beer_hoje"] + t[list(cd.CENTRAL)].sum(axis=1))
    ed = cd.editar(R, fs.ler_ficha(cd.Path(cd.__file__).parent), "casa.json", "2026-01-01")
    assert ed["sugestoes"] == [] and ed["modo"] == "condicionado"


def test_combinar_so_usa_erros_conhecidos():
    from analises.teste_cambio_7a import combinar
    rng = np.random.default_rng(0)
    E = {"a": rng.normal(0, 1, (40, pj.H)), "b": rng.normal(0, 5, (40, pj.H))}
    e, W = combinar(E, ("a", "b"))
    assert np.allclose(W.sum(axis=2), 1) and np.allclose(W[0], 0.5) and W[-1, 0, 0] > 0.8
    E2 = {k: v.copy() for k, v in E.items()}
    E2["b"][30:] = 0.0                                  # muda só o futuro
    assert np.allclose(combinar(E2, ("a", "b"))[1][30, :1], W[30, :1])

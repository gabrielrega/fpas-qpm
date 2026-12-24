"""Testes da 7D: satélites de preços por grupo, bandeiras e preço de produtor (sem rede)."""
import numpy as np
import pandas as pd
import pytest

from satelites import precos_comum as pc
from satelites.administrados import administrados_modelo as am
from satelites.combustiveis import combustiveis_modelo as cm
from satelites.eletricidade import eletricidade_modelo as em

P = lambda s: pd.Period(s, freq="M")  # noqa: E731


def test_anualizar_e_carrego():
    assert pc.anualizar([0.5, 0.5, 0.5]) == pytest.approx(100 * (1.005 ** 12 - 1))
    i = pd.date_range("2020-01-01", "2020-12-01", freq="MS")
    s = pd.Series(np.exp(0.01 * np.arange(12)), index=i)
    c = pc.carrego(s, pd.Period("2020Q4", freq="Q"))
    assert c[0] == pytest.approx(400 * 0.01, rel=0.02) and c[1:] == pytest.approx([0, 0, 0])


def test_criterio_exige_bater_as_duas_referencias():
    x = {h: {"modelo": 1.0, "ar1": 1.2, "ipca": 1.1} for h in pc.HORIZONTES}
    assert pc.passa(x)
    x[2]["ipca"] = 0.9
    assert not pc.passa(x)


def test_trocar_grupo_so_move_o_proprio_grupo():
    ed = pc.edicao_ipca({k: pd.Series(0.4, index=pd.date_range("2010-01-01", "2026-11-01", freq="MS")) for k in pc.GRUPOS})
    if ed is None:
        pytest.skip("sem edição do satélite de IPCA")
    t = [str(q) for q in ed["grupos"].index][:1]
    g = float(ed["grupos"]["adm"].iloc[0])
    novo, base, peso = pc.trocar_grupo("adm", t, [g], ed)[t[0]]
    assert novo == pytest.approx(base)
    assert pc.trocar_grupo("adm", t, [g + 1], ed)[t[0]][0] == pytest.approx(base + peso) and 0 < peso < 1


def test_premissas_das_bandeiras_sem_buraco():
    b, bonus = em.bandeiras()
    assert b.index[0] == P("2015-01") and len(b) == (b.index[-1] - b.index[0]).n + 1
    assert (b["valor"] >= 0).all() and set(b.loc[b["cor"] == "verde", "valor"]) == {0.0}
    assert all(m >= P("2015-01") for m in bonus)


def test_bandeira_e_devolucao_do_bonus():
    m = pd.period_range("2010-01", "2026-11", freq="M")
    band = pd.DataFrame({"valor": [0.0, 2.0] * 72, "cor": "x"}, index=pd.period_range("2015-01", periods=144, freq="M"))
    v = band["valor"].reindex(m).fillna(0.0)
    y = 0.3 + 1.5 * v.diff().fillna(0)
    y[P("2025-08")] -= 10.0
    y[P("2025-09")] += 10.0
    ear = pd.Series(50.0, index=pd.date_range("2010-01-01", "2026-11-30", freq="D"))
    d = em.painel(ear, y, band, [P("2025-08")])
    r = em._ajustar(d, P("2026-12"))
    assert r.params["dband"] == pytest.approx(1.5)
    assert em.prever(d, P("2025-09"), r) == pytest.approx(y[P("2025-09")])
    assert em.prever(d, P("2026-12"), r) == pytest.approx(0.3 + 3.0)
    assert not d.loc[P("2027-01"), "conhecida"] and d.loc[P("2027-01"), "dband"] == 0


def test_defasagem_desconta_tributo_e_soma_subvencao(tmp_path):
    f = tmp_path / "p.toml"
    f.write_text('gasolina = [{desde = "2026-01-01", liquido = 0.5}, {desde = "2026-06-01", liquido = -1.0}]')
    s = pd.date_range("2025-12-01", "2026-12-07", freq="W-MON")
    liq = cm.liquido("gasolina", s, f)
    assert np.isnan(liq.iloc[0]) and liq.loc["2026-03-02"] == 0.5 and liq.iloc[-1] == -1.0
    d = cm.defasagem(pd.Series(3.0, index=s), pd.Series(3.0, index=s), liq)
    assert d["rs"].iloc[-1] == pytest.approx(1.0) and d["rs"].iloc[0] == pytest.approx(-0.5)
    assert d["pct"].iloc[-1] == pytest.approx(100 / 3)


def test_premissas_dos_combustiveis_em_ordem():
    s = pd.date_range("2024-01-01", "2026-12-21", freq="W-MON")
    for k in cm.PRODUTOR:
        assert cm.liquido(k, s).notna().all()


def _produtor():
    s = pd.date_range("2016-01-04", "2026-12-07", freq="W-MON")
    return pd.Series(np.exp(1 + 0.1 * np.sin(np.arange(len(s)) / 9)), index=s)


def test_mes_em_curso_pelo_produtor():
    p = _produtor()
    x = cm.painel_produtor(pd.Series(dtype=float, index=pd.PeriodIndex([], freq="M"), name="y"), p)
    y = (0.1 + 0.3 * x["dp"] + 0.2 * x["fim"]).loc[:P("2026-11")]
    m = cm.mes_em_curso(cm.painel_produtor(y, p))
    assert m[0] == P("2026-12") and m[1] == pytest.approx(0.1 + 0.3 * x["dp"].iloc[-1] + 0.2 * x["fim"].iloc[-1], abs=1e-6)


def test_administrados_por_item():
    m = pd.period_range("2006-07", "2026-11", freq="M")
    var = pd.DataFrame(0.4, index=m, columns=list(am.ITENS))
    peso = pd.DataFrame(2.4, index=m, columns=list(am.ITENS))
    adm = pd.Series(0.4, index=m.to_timestamp())
    ear = pd.Series(50.0, index=pd.date_range("2006-07-01", "2026-11-30", freq="D"))
    d = {"grupos": {"adm": adm}, "var": var, "peso": peso, "produtor": {k: _produtor() for k in cm.PRODUTOR},
         "energia": em.painel(ear, var["energia"], *em.bandeiras())}
    v, w = am.itens_completos(d)
    assert v["demais"].dropna().to_numpy() == pytest.approx(0.4) and float(w["demais"].iloc[-1]) == pytest.approx(2.0)
    p = am.projetar_itens(d, v, m[-1], 6)
    assert len(p) == 6 and p.index[0] == P("2026-12")
    assert p["agua"].to_numpy() == pytest.approx(0.4) and (p["gasolina"].iloc[1:] == am.INFLACAO_MES).all()
    a = am.agregar(pd.DataFrame(0.7, index=p.index, columns=v.columns), w.iloc[-1])
    assert a.to_numpy() == pytest.approx(0.7)


def test_sugestao_junta_os_dois_grupos(tmp_path):
    import json

    from fpas import satelite as fs
    q = pd.period_range("2026Q4", periods=5, freq="Q")
    ed = {"edicao": "e1", "grupos": pd.DataFrame({k: 4.0 for k in pc.GRUPOS}, index=q), "bloco": {"DLA_CPIN": {}, "DLA_CPIX": {}}}
    av = {h: {"modelo": 1.0, "ar1": 2.0, "ipca": 2.0, "p_ar1": 0.1, "p_ipca": 0.1, "n": 9} for h in pc.HORIZONTES}
    i = pd.date_range("2018-01-01", "2026-09-01", freq="MS")
    mens = {k: pd.Series(0.3, index=i) for k in pc.GRUPOS}
    real = pd.Series(4.0, index=pd.period_range("2018Q1", "2026Q3", freq="Q"))
    ficha = {"chave": "x", "nome": "Administrados", "modos": ["independente"], "criterio": "c"}
    m = lambda g, p, **k: pc.montar(ficha, g, real, mens, [p] * pc.H, av, ed, **k)  # noqa: E731
    alim = m("alim", 6.0, sugerir=False)
    assert alim["sugestoes"] == []
    f = tmp_path / "ultima.json"
    f.write_text(json.dumps(alim))
    outro = pc.outro_grupo("alim", f, "2026-09", "e1")
    from qpm.modelo import PESOS_GRUPOS as w
    wa = w["alim"] / (w["alim"] + w["adm"])
    s = m("adm", 5.0, outro=outro)["sugestoes"]
    assert len(s) == pc.H and s[0]["valor"] == pytest.approx(4 + wa * 2 + (1 - wa) * 1, abs=1e-3)
    assert s[0]["opcao"] == "com alimentação no domicílio"
    assert s[0]["banda"][1] - s[0]["valor"] == pytest.approx(1.645 * np.hypot(wa, 1 - wa), abs=1e-3)
    # outro IPCA ou outra edição: não junta
    assert pc.outro_grupo("alim", f, "2026-10", "e1") is None and pc.outro_grupo("alim", f, "2026-09", "e2") is None
    so = m("adm", 5.0)
    assert so["sugestoes"][0]["valor"] == pytest.approx(4 + (1 - wa), abs=1e-3) and "opcao" not in so["sugestoes"][0] and so["avisos"]
    assert fs.mesmo_resultado(so, so)

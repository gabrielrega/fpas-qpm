"""Borda irregular: dados já divulgados dos trimestres seguintes ao último com
PIB entram no filtro (ADR 0043). Rodam sem rede, sobre dados/cache."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qpm import congelar, dados, motor, rodada
from qpm import modelo as M

RAIZ = Path(__file__).resolve().parent.parent
CORTE = pd.Timestamp("2026-11-30")


@pytest.fixture(scope="module")
def bruto():
    """Dados da cópia local, cortados em 30/11/2026 e com o PIB até 2026T2."""
    import fpas.dados as FD

    def falha(*a, **k):
        raise OSError("sem rede nos testes")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(FD, "_get", falha)
        mp.setattr(dados, "_get", falha)
        mp.setattr(dados, "_salvar_cache", lambda *a, **k: None)
        for n in ("serie_sgs", "tabela_sidra"):
            mp.setattr(dados, n, falha)
        mp.setattr(dados, "fred", lambda *a, **k: falha())
        try:
            b, _ = dados.baixar()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"cópia local incompleta: {e}")
    out = {}
    for k, s in b.items():
        if isinstance(s, pd.DataFrame):
            out[k] = s[s["Data"] <= CORTE].copy()
        else:
            s = s.copy()
            idx = s.index.to_timestamp() if isinstance(s.index, pd.PeriodIndex) else s.index
            out[k] = s[idx <= CORTE]
    pib = out["pib_dessaz"]
    q = pib.index.to_period("Q") if not isinstance(pib.index, pd.PeriodIndex) else pib.index
    out["pib_dessaz"] = pib[q <= pd.Period("2026Q2")]
    return out


def test_montar_nao_muda_o_bruto(bruto):
    a = dados.montar(bruto).round(6).to_csv()
    b = dados.montar(bruto).round(6).to_csv()
    assert a == b


def test_borda_trimestres_e_colunas(bruto):
    base = dados.montar(bruto)
    assert str(base.index[-1]) == "2026Q2"
    obs, meses = dados.borda(bruto, base.index[-1])
    assert [str(q) for q in obs.index] == ["2026Q3", "2026Q4"]
    assert obs["L_GDP"].isna().all()
    # 2026T3 fechado: IPCA, núcleo e câmbio real entram como no histórico
    assert np.isfinite(obs.loc[pd.Period("2026Q3"), ["DLA_CPI", "DLA_CPIX", "L_Z"]]).all()
    assert "DLA_CPI" in meses["2026Q3"]["completos"]
    # 2026T4 em curso: só Selic, câmbio nominal e expectativas
    q4 = obs.loc[pd.Period("2026Q4")]
    assert set(q4[np.isfinite(q4)].index) <= set(dados.OBS_PARCIAIS) | {"D4L_CPI_META"}
    assert np.isfinite(q4[["RS", "L_S", "E12", "D4L_CPI_TAR"]]).all()
    assert meses["2026Q4"]["selic"] == ["10/2026", "11/2026"]


def test_borda_vazia_sem_dado_novo(bruto):
    base = dados.montar(bruto)
    obs, meses = dados.borda(bruto, pd.Period("2026Q4"))
    assert obs.empty and meses == {}


# ---------------------------------------------------------------------------
# Filtro e projeção com a borda (base simulada pelo próprio modelo)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def sol():
    return motor.resolver(motor.ler_modelo())


@pytest.fixture(scope="module")
def simulado(sol):
    from tests.test_motor import base_simulada
    base, X = base_simulada(sol, T=64, semente=7)
    hist = base.iloc[:-2]
    b = base.iloc[-2:].copy()
    b["L_S"] = 100 * np.log(b.pop("PTAX"))
    # penúltimo: trimestre fechado sem PIB; último: só as parciais
    b.loc[b.index[0], "L_GDP"] = np.nan
    for c in b.columns:
        if c not in dados.OBS_PARCIAIS:
            b.loc[b.index[1], c] = np.nan
    return hist, b, X


def test_sem_borda_igual_a_antes(sol, simulado):
    hist, _, _ = simulado
    f0 = rodada.filtrar(sol, hist)
    f1 = rodada.filtrar(sol, hist, hist.iloc[0:0].reindex(columns=list(M.OBSERVAVEIS) + ["L_S"]))
    assert np.allclose(f0["xs"], f1["xs"]) and len(f1["borda"]) == 0
    # câmbio nominal no último trimestre = PTAX
    assert f0["xs"][-1, sol.modelo.idx("L_S")] == pytest.approx(100 * np.log(hist["PTAX"].iloc[-1]), abs=1e-3)


def test_borda_reproduz_o_filtro(sol, simulado):
    m = sol.modelo
    hist, b, _ = simulado
    f = rodada.filtrar(sol, hist, b)
    assert f["borda"].shape == (2, len(m.choques)) and f["cov_borda"].shape[0] == 2
    X, E = motor.projetar(sol, f["xs"][-1], 8, borda=f["borda"])
    assert not np.any(E)
    # a base passa pelos dados da borda
    for p, q in enumerate(b.index):
        for v in b.columns:
            if np.isfinite(b.loc[q, v]):
                assert X[p, m.idx(v)] == pytest.approx(b.loc[q, v], abs=5e-3), (q, v)
    # e fica mais perto da verdade que a base sem borda
    _, _, Xv = simulado
    f0 = rodada.filtrar(sol, hist)
    X0, _ = motor.projetar(sol, f0["xs"][-1], 8)
    i = m.idx("RS")
    assert abs(X[1, i] - Xv[-1, i]) <= abs(X0[1, i] - Xv[-1, i]) + 1e-9
    # incerteza menor nos trimestres da borda
    from qpm import leque
    S0 = leque.covariancias(sol, f0["P0"], 4)
    S1 = leque.covariancias(sol, f["P0"], 4, inicio=f["cov_borda"])
    assert S1[1][i, i] < S0[1][i, i]


def test_tunes_por_cima_da_borda(sol, simulado):
    m = sol.modelo
    hist, b, _ = simulado
    f = rodada.filtrar(sol, hist, b)
    tunes = [{"var": "RS", "passo": 1, "valor": 11.0}, {"var": "D4L_CPI", "passo": 2, "valor": 4.0}]
    X, E = motor.projetar(sol, f["xs"][-1], 8, tunes, borda=f["borda"])
    assert motor.exibir("RS", X[0, m.idx("RS")]) == pytest.approx(11.0, abs=1e-6)
    assert motor.exibir("D4L_CPI", X[1, m.idx("D4L_CPI")]) == pytest.approx(4.0, abs=1e-6)
    # E só tem os choques dos tunes
    assert np.count_nonzero(E) == 2


@pytest.fixture(scope="module")
def estado_borda(sol, simulado):
    hist, b, _ = simulado
    m, s, xs, P0, f = rodada.estimar(hist, cov_final=True, borda=b)
    bor = {"choques": f["borda"], "covs": f["cov_borda"], "observado": b, "meses": {}}
    e = rodada.montar_estado(hist, m, s, xs, "2026-01-01", {"fontes": {}}, {}, P0=P0, borda=bor)
    return json.loads(json.dumps(e))


def test_estado_grava_a_borda(estado_borda, simulado):
    _, b, _ = simulado
    e = estado_borda
    assert e["borda"]["trimestres"] == [str(q) for q in b.index]
    assert len(e["solucao"]["borda"]) == 2 and len(e["solucao"]["cov_borda"]) == 2
    # base sem tunes no congelamento = base da vintage
    serie, _, choques = congelar.calcular(e, [])
    assert np.allclose(np.array(serie["RS"], float), np.array(e["base"]["RS"], float), atol=2e-4)
    assert choques == {}
    # decomposição da base: a borda está nas contribuições, não nos tunes
    d = congelar.historia(e, [])["decomposicao"]
    assert all(abs(x) < 1e-6 for g in d["tunes"]["RS"].values() for x in g)


def test_avaliacao_com_borda(sol, simulado, estado_borda):
    """Sem revisão de dados, a parcela de dados continua zero com a borda."""
    from qpm import avaliar
    hist, _, _ = simulado
    e = estado_borda
    p = e["trimestres_proj"]
    tunes = [{"var": "RS", "trimestre": p[0], "valor": 9.0}]
    serie, _, _ = congelar.calcular(e, tunes)
    rev = avaliar.base_revista(e, hist)
    for v in ["RS", "D4L_CPI", "DLA_GDP"]:
        assert np.allclose(rev[v], np.array(e["base"][v], float), atol=2e-3), v


@pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")
def test_paridade_borda(estado_borda, tmp_path):
    e = estado_borda
    p = e["trimestres_proj"]
    tunes = [{"var": "RS", "trimestre": p[0], "valor": 12.0},
             {"var": "D4L_CPI", "trimestre": p[2], "valor": 4.0},
             {"var": "RS", "trimestre": p[4], "valor": 10.0, "antecipado": True}]
    serie_py, _, _ = congelar.calcular(e, tunes)
    hist_py = congelar.historia(e, tunes)
    (tmp_path / "e.json").write_text(json.dumps(e)); (tmp_path / "t.json").write_text(json.dumps(tunes))
    (tmp_path / "t.mjs").write_text(f"""
import {{ calcular }} from "{(RAIZ / 'site' / 'motor.js').as_uri()}";
import fs from "fs";
const r = calcular(JSON.parse(fs.readFileSync("{tmp_path / 'e.json'}")), JSON.parse(fs.readFileSync("{tmp_path / 't.json'}")));
console.log(JSON.stringify({{serie: r.serie, leque: r.leque, dec: r.decomposicao}}));
""")
    out = json.loads(subprocess.check_output(["node", str(tmp_path / "t.mjs")]))
    for k, v in serie_py.items():
        assert np.allclose(np.array(v, float), np.array(out["serie"][k], float), atol=2e-4), k
    for v, d in hist_py["leque"]["bandas"].items():
        assert np.allclose(d["dp"], out["leque"]["bandas"][v]["dp"], atol=1e-5), v
    for parte in ("contrib", "tunes"):
        for v, d in hist_py["decomposicao"][parte].items():
            for g, x in d.items():
                assert np.allclose(x, out["dec"][parte][v][g], atol=2e-4), (parte, v, g)


def test_brent_entra_com_o_trimestre_em_curso(bruto):
    """Desde o primeiro mês, sem salto quando o terceiro começa (ADR 0077)."""
    ult = dados.montar(bruto).index[-1]
    for fim, n in (("2026-10-20", 1), ("2026-11-30", 2)):
        b = dict(bruto, brent=bruto["brent"][:fim])
        obs, meses = dados.borda(b, ult)
        m = b["brent"]["2026-10-01":].resample("MS").mean()
        assert len(m) == n and obs.loc[pd.Period("2026Q4"), "L_POIL"] == pytest.approx(100 * np.log(m.mean()))
        assert len(meses["2026Q4"]["brent"]) == n and "L_POIL" not in meses["2026Q4"]["completos"]


def test_mercado_conhecido():
    """Meta só quando vai até 31/12; dezembro em curso completa com a última PTAX (ADR 0079)."""
    dias = pd.bdate_range("2025-01-01", "2026-12-23")
    ptax = pd.Series(5.0, index=dias)
    ptax["2026-12-23"] = 6.0
    ipca = pd.Series(0.4, index=pd.date_range("2015-01-01", "2026-11-01", freq="MS"))
    meta = pd.Series(15.0, index=pd.date_range("2025-01-01", "2026-12-20"))
    b = {"ptax_dia": ptax, "ipca": ipca, "meta_selic": meta, "pib_ano": pd.Series({2025: 2.5})}
    c = dados.mercado_conhecido(b)
    assert c["anos"]["2025"] == {"selic_fim": 15.0, "cambio_dez": 5.0, "pib": 2.5}
    assert "selic_fim" not in c["anos"]["2026"] and c["anos"]["2026"]["cambio_ate"] == "2026-12-23"
    n, falta = 17, 6
    assert c["anos"]["2026"]["cambio_dez"] == pytest.approx(((n - 1) * 5 + 6 + falta * 6) / (n + falta), abs=1e-3)
    b["meta_selic"] = pd.concat([meta, pd.Series(13.75, index=pd.date_range("2026-12-21", "2027-01-27"))])
    assert dados.mercado_conhecido(b)["anos"]["2026"]["selic_fim"] == 13.75
    a = c["ipca_ano"]
    assert a["faltam"] == 1 and a["ultimo"] == "2026-11" and a["media"] == pytest.approx(0.4) and a["acumulado"] == pytest.approx(4.49, abs=0.01)


def test_ptax_completa_o_trimestre_com_a_ultima_cotacao(bruto):
    """Dias publicados e a última cotação até o fim do trimestre (ADR 0080)."""
    mensal = bruto["ptax"][:"2026-10-31"]
    dia = pd.Series(5.0, index=pd.bdate_range("2026-10-01", "2026-11-10"))
    dia.iloc[-1] = 6.0
    s, ate = dados.ptax_mensal({"ptax": mensal, "ptax_dia": dia})
    n = len(pd.bdate_range("2026-11-01", "2026-11-30"))
    assert ate == pd.Timestamp("2026-11-10") and len(s) == len(mensal) + 2
    assert s["2026-11-01"] == pytest.approx((6 * 5 + (n - 6) * 6) / n) and s["2026-12-01"] == 6.0
    obs, meses = dados.borda(dict(bruto, ptax=mensal, ptax_dia=dia), pd.Period("2026Q3"))
    assert obs.loc[pd.Period("2026Q4"), "L_S"] == pytest.approx(100 * np.log(s["2026-10-01":].mean()))
    assert meses["2026Q4"]["ptax"] == ["10/2026", "11/2026"] and meses["2026Q4"]["ptax_ate"] == "2026-11-10"
    # sem PTAX diária mais nova, só os meses fechados
    assert dados.ptax_mensal({"ptax": mensal, "ptax_dia": dia[:"2026-10-20"]})[1] is None
    p = dados.parcial(dict(bruto, ptax=mensal, ptax_dia=dia), pd.Period("2026Q3"))["series"]["ptax"]
    assert p["ate"] == "2026-11-10" and p["valor"] == pytest.approx(s["2026-10-01":].mean(), abs=1e-4)


def test_pib_do_ano_na_definicao_do_ibge():
    """Sem projeção, dá o IBGE; na projeção, o bissexto soma num ano e sai no outro (ADR 0081)."""
    from qpm import rodada
    tri = [f"{a}Q{k}" for a in range(2025, 2030) for k in range(1, 5)]
    nivel = [1.005 ** i for i in range(20)]
    nsa = {q: 100 + 3 * i % 7 for i, q in enumerate(tri[:8])}
    f = lambda b: rodada.pib_do_ano(tri, nivel, {"nsa": nsa, "bissexto": b})
    sem, com = f(0.0), f(1.0)
    assert com[2026] == sem[2026] == pytest.approx(100 * (sum(list(nsa.values())[4:]) / sum(list(nsa.values())[:4]) - 1))
    assert sem[2028] == pytest.approx(100 * (1.005 ** 4 - 1)) and com[2027] == pytest.approx(sem[2027])
    assert 0.2 < com[2028] - sem[2028] < 0.3 and -0.3 < com[2029] - sem[2029] < -0.2


def test_efeito_do_bissexto_estimado():
    ix = pd.period_range("1996Q1", "2026Q3", freq="Q")
    sa = pd.Series(100 * 1.005 ** np.arange(len(ix)), index=ix)
    dia = np.array([1.2 * (t.quarter == 1) * (t.year % 4 == 0) for t in ix])
    r = dados.pib_ibge({"pib_volume": sa * np.exp(dia / 100), "pib_dessaz": sa}, pd.Period("2026Q2"))
    assert r["bissexto"] == pytest.approx(1.2, abs=1e-3) and list(r["nsa"])[-1] == "2026Q2"
    assert dados.pib_ibge({"pib_dessaz": sa}, ix[-1]) is None

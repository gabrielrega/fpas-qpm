"""Testes dos itens 7.18 e 7.19: função de produção, fatores, arrecadação, IPP e dados brutos (sem rede)."""
import subprocess

import numpy as np
import pandas as pd
import pytest

from blocos import contas_fiscais as cf
from fpas import brutos
from satelites.hiato import hiato_modelo as hm
from satelites.igp import igp_modelo as im
from satelites.pib import fatores


def test_capital_em_estado_estacionario():
    q = pd.period_range("1996Q1", periods=400, freq="Q")
    k = hm.capital(pd.Series(100.0, index=q), pd.Series(100.0, index=q))
    dq = 1 - (1 - hm.DEPRECIACAO) ** 0.25
    assert k.iloc[-1] == pytest.approx(hm.FBCF_PIB / 4 / dq, rel=0.02)


def test_funcao_de_producao_recupera_o_ciclo():
    q = pd.period_range("2004Q1", "2026Q3", freq="Q")
    n = np.arange(len(q))
    nuci, u = 80 + 2 * np.sin(n / 3), 9 - np.sin(n / 3)
    k, pea = np.exp(1 + 0.005 * n), np.exp(11 + 0.003 * n)
    d = pd.DataFrame({"UNR": u, "NUCI": nuci, "K": k, "OCUP": pea * (1 - u / 100)}, index=q)
    d["L_GDP"] = 100 * (0.002 * n + hm.ALFA * np.log(k * nuci / 100) + (1 - hm.ALFA) * np.log(d["OCUP"]))
    g = hm.funcao_producao(d)
    esperado = 100 * (hm.ALFA * np.log(nuci / nuci.mean()) + (1 - hm.ALFA) * np.log((1 - u / 100) / (1 - 0.09)))
    assert np.corrcoef(g, esperado)[0, 1] > 0.99 and abs(g.mean()) < 0.2
    # sem ocupação antes de 2012, o hiato quase não muda
    d.loc[d.index < pd.Period("2012Q1", freq="Q"), "OCUP"] = np.nan
    assert (hm.funcao_producao(d) - g).abs().max() < 0.05


def _painel():
    rng = np.random.default_rng(0)
    m = pd.period_range("2005-01", "2019-12", freq="M")
    f = np.zeros(len(m))
    for i in range(1, len(m)):
        f[i] = 0.5 * f[i - 1] + rng.normal(0, 0.5)
    mens = {k: pd.Series(100 * np.exp(np.cumsum(0.2 + f + rng.normal(0, 0.2, len(m))) / 100), index=m.to_timestamp()) for k in ("ibc", "pim", "pmc")}
    n = pd.Series(np.exp(np.cumsum(0.2 + f) / 100), index=m)
    pib = n.groupby(m.asfreq("Q")).mean()
    return mens, pib.set_axis(pib.index.to_timestamp()), pib


def test_fatores_usa_os_meses_do_alvo():
    mens, pib, p = _painel()
    alvo = pd.Period("2019Q4", freq="Q")
    x, q = fatores.painel(mens, pib, alvo, pd.Period("2019-10", freq="M"))
    assert x.index[-1] == pd.Period("2019-12", freq="M") and x.iloc[-2:].isna().all().all() and x.loc["2019-10"].notna().all()
    assert q.index[-1] == alvo and np.isnan(q["pib"].iloc[-1]) and np.isfinite(q["pib"].iloc[-2])
    obs = 100 * (p[alvo] / p[alvo - 1] - 1)
    v, par = fatores.prever(*fatores.painel(mens, pib, alvo))
    assert v == pytest.approx(obs, abs=0.35)
    assert fatores.prever(x, q, par)[1] is par


def test_arrecadacao():
    ano = pd.to_datetime([f"{a}-12-01" for a in range(2000, 2026)])
    y = pd.Series(1000 * 1.08 ** np.arange(26), index=pd.to_datetime([f"{a}-01-01" for a in range(2000, 2026)]))
    a = pd.Series(200 * 1.08 ** (1.2 * np.arange(26)), index=ano)
    c = pd.Series([0.9 * a.iloc[-1], 1.0 * a.iloc[-1]], index=pd.to_datetime(["2025-11-01", "2026-11-01"]))
    ins = cf.insumos_receita(a, c, y)
    assert ins["elasticidade"] == pytest.approx(1.2, abs=1e-3) and ins["mes"] == 11 and ins["ano"] == 2026
    pn = [{"ano": 2026, "nominal": 10.0, "pib_nominal": 7000.0}, {"ano": 2027, "nominal": 5.0, "pib_nominal": 7350.0}]
    r = cf.projetar_receita(ins, pn)
    r25 = float(a.iloc[-1])
    assert r[2026]["receita_rs"] == pytest.approx(r25 + 0.1 * r25 * 1.1 ** 1.2, rel=1e-3)
    assert r[2027]["receita_var"] == pytest.approx(100 * (1.05 ** 1.2 - 1), abs=0.02)
    assert r[2027]["receita_pib"] == pytest.approx(100 * r[2027]["receita_rs"] / 7350, abs=0.01)
    assert cf.projetar_receita(ins, []) == {}


def test_tabela_da_receita_federal():
    p = pd.DataFrame([[None] * 3, ["RECEITAS", "ARRECADAÇÃO", None], [None, "1995", 1996.0], ["IMPOSTO", 1.0, 2.0],
                      ["TOTAL GERAL [E]=[C]+[D]", 10.0, 20.0]])
    assert cf._tabela_rfb(p) == {1995: 10.0, 1996: 20.0}


def test_tabela_ipp():
    m = pd.period_range("2024-01", periods=14, freq="M")
    p = pd.DataFrame({c: 100 * 1.01 ** np.arange(14) for c in im.IPP}, index=m)
    t = im.tabela_ipp(p)
    assert len(t) == len(im.IPP) and t[0][1:] == [1.0, pytest.approx(3.03), pytest.approx(12.68)]


def test_dados_brutos_de_uma_vintage(tmp_path):
    g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True, capture_output=True)  # noqa: E731
    cache, v1, v2 = tmp_path / "dados/cache", tmp_path / "vintages/v1", tmp_path / "vintages/v2"
    for p in (cache, v1, v2):
        p.mkdir(parents=True)
    g("init", "-q")
    (cache / "s.csv").write_text("data,valor\n2026-01-01,1.0\n")
    (v1 / "hash.txt").write_text("a")
    g("add", "-A")
    g("commit", "-qm", "v1")
    (cache / "s.csv").write_text("data,valor\n2026-01-01,2.0\n")
    (v2 / "hash.txt").write_text("b")
    import json
    (v2 / brutos.ARQUIVO).write_text(json.dumps(brutos.manifesto(cache)))
    g("add", "-A")
    g("commit", "-qm", "v2")
    (cache / "s.csv").write_text("data,valor\n2026-01-01,3.0\n")
    assert brutos.ler("v1", "s", tmp_path).iloc[0] == 1.0 and brutos.ler("v2", "s", tmp_path).iloc[0] == 2.0
    assert brutos.restaurar("v2", tmp_path / "r", tmp_path) == (1, []) and (tmp_path / "r/s.csv").read_text().endswith("2.0\n")
    with pytest.raises(LookupError):
        brutos.arquivos("nada", tmp_path)

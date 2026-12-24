"""Testes da base comum dos satélites e dos blocos a jusante (sem rede)."""
import json
from pathlib import Path

import numpy as np
import pytest

from fpas import avaliacao as fav
from fpas import satelite as fs

RAIZ = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("pasta", sorted(p.parent for p in (RAIZ / "satelites").glob("*/ficha.toml")),
                         ids=lambda p: p.name)
def test_ficha_valida(pasta):
    """Toda ficha tem os campos obrigatórios, chave igual à pasta e variáveis
    da ponte que o QPM aceita como tune."""
    from qpm import modelo as M
    f = fs.ler_ficha(pasta)
    assert f["chave"] == pasta.name
    assert f["tema"] in fs.TEMAS, f"{pasta.name}: tema {f['tema']!r} fora de fpas.satelite.TEMAS"
    for v in f.get("ponte", {}).get("variaveis", []):
        assert v in M.TUNAVEIS, f"{pasta.name}: {v} não é tunável"
    for v in f.get("condicionado", {}).get("usa", []):
        assert v in M.ROTULOS or v == "S", f"{pasta.name}: {v} não está na projeção da casa"
    if "condicionado" in f["modos"]:
        assert f.get("condicionado", {}).get("usa"), f"{pasta.name}: modo condicionado sem variáveis da casa"


@pytest.mark.parametrize("pasta", sorted(p.parent for p in (RAIZ / "satelites").glob("*/ficha.toml")),
                         ids=lambda p: p.name)
def test_ultima_edicao_no_formato(pasta):
    """A última edição gravada segue o formato comum e as sugestões não usam
    variável que o satélite recebeu da casa (sem circularidade)."""
    f = fs.ler_ficha(pasta)
    for modo in f["modos"]:
        arq = fs.pasta_saida(pasta, modo) / "ultima.json"
        if not arq.exists():
            continue
        ed = json.loads(arq.read_text())
        for campo in ("satelite", "edicao", "modo", "chave", "resumo", "tabelas", "graficos", "avaliacao", "sugestoes"):
            assert campo in ed, f"{pasta.name}/{modo}: falta {campo}"
        assert ed["avaliacao"]["status"] in ("passa", "nao_passa", "premissa")
        usa = set(f.get("condicionado", {}).get("usa", [])) if modo == "condicionado" else set()
        for s in ed["sugestoes"]:
            assert s["var"] not in usa
            assert s["var"] in f.get("ponte", {}).get("variaveis", [s["var"]])


def test_gravar_e_relatorio(tmp_path):
    """Gravar uma edição cria a saída, o histórico e o relatório; a mesma
    chave não grava de novo, salvo forçando."""
    pasta = tmp_path / "teste"
    pasta.mkdir()
    (pasta / "ficha.toml").write_text(
        'chave = "teste"\nnome = "Teste"\npergunta = "?"\ntema = "T"\nfrequencia = "f"\nhorizonte = "h"\n'
        'modos = ["independente"]\ncriterio = "c"\nmetodo = "m"\n')
    ficha = fs.ler_ficha(pasta)
    t = fs.tabela("Tabela", ["Ano", "Valor"], [[2026, 1.234]], "nota", 1)
    g = fs.grafico("Gráfico", ["a", "b"], [{"nome": "s", "valores": [1, 2], "inferior": [0, 1], "superior": [2, 3]}], "%")
    av = fav.resumo("crit", "passa", [["h=1", 0.1]], ["h", "RMSE"], "p.p.")
    ed = fs.edicao(ficha, "2026-11", "independente", {"k": 1}, ["destaque"], [t], [g], av,
                   [fs.sugestao("RS", "2027Q1", 13.5, "teste", banda=(13, 14))])
    assert fs.gravar(pasta, ed)
    saida = pasta / "saida"
    for nome in ("ultima.json", "2026-11.json", "edicoes.json", "relatorio.md", "relatorio.html", "tabela-1.csv"):
        assert (saida / nome).exists(), nome
    assert "1,2" in (saida / "relatorio.md").read_text()
    assert not fs.gravar(pasta, ed)
    # forçar compara o resultado: ruído, hora, origem e erro de download não regravam
    igual = {**ed, "gerado_em": "x", "origem": "y", "edicao": "z", "fontes": {"BCB": "SGS"},
             "tabelas": [fs.tabela("Tabela", ["Ano", "Valor"], [[2026, 1.234 + 1e-12]], "nota", 1)]}
    base = {**ed, "fontes": {"BCB": "SGS, cópia local até 23/12/2026 (download falhou: A)"}}
    assert fs.gravar(pasta, base, forcar=True)
    assert not fs.gravar(pasta, igual, forcar=True)
    assert json.loads((saida / "ultima.json").read_text())["gerado_em"] == ed["gerado_em"]
    outro = {**igual, "tabelas": [fs.tabela("Tabela", ["Ano", "Valor"], [[2026, 1.235]], "nota", 1)]}
    assert not fs.mesmo_resultado(igual, outro) and not fs.mesmo_resultado(igual, {**igual, "fontes": {"BCB": "Focus"}})
    (pasta / "ficha.toml").write_text((pasta / "ficha.toml").read_text().replace('metodo = "m"', 'metodo = "novo"'))
    assert fs.gravar(pasta, base, forcar=True)      # a ficha entra no relatório
    with pytest.raises(ValueError):
        fs.edicao(ficha, "x", "condicionado", {})


def test_metricas_e_dm():
    """Métricas e Diebold-Mariano no formato comum."""
    m = fav.metricas([1, -1, np.nan, 2])
    assert m["n"] == 3 and m["rmse"] == pytest.approx(np.sqrt(2), abs=1e-4)
    rng = np.random.default_rng(0)
    e = rng.standard_normal(60)
    d = fav.diebold_mariano(e * 0.5, e)
    assert d["estat"] < 0 and d["p"] < 0.05
    assert fav.diebold_mariano([1, 2], [1, 2]) is None


def test_desvio_trimestral_ipca():
    """Banda do IPCA trimestral: zero meses projetados, sem banda; mais meses, mais incerteza."""
    from satelites.ipca.ponte import desvio_trimestral
    r = {"1": 0.28, "3": 0.31, "6": 0.33}
    assert desvio_trimestral(r, 0, 1) is None
    assert desvio_trimestral(r, 1, 1) == pytest.approx(4 * 0.28)
    assert desvio_trimestral(r, 3, 1) > desvio_trimestral(r, 1, 1)


def test_mercado_identidades():
    """Definições de mercado: IPCA igual ao do modelo; Selic e câmbio de fim de
    ano pelas fórmulas; médias anuais."""
    from blocos.mercado import ALFA_CAMBIO, ALFA_SELIC, SPREAD_META, anual_mercado
    tri = ["2026Q1", "2026Q2", "2026Q3", "2026Q4", "2027Q1"]
    s = {"D4L_CPI": [4, 4.5, 5, 5.2, 4], "RS": [15, 15, 14, 13, 12], "S": [5, 5.2, 5.4, 5.6, 5.8]}
    l, = anual_mercado(tri, s)
    assert l["ano"] == 2026 and l["ipca"] == 5.2
    assert l["selic_fim"] == pytest.approx(13 + ALFA_SELIC * (13 - 14) + SPREAD_META, abs=1e-6)
    assert l["cambio_dez"] == pytest.approx(5.6 + ALFA_CAMBIO * 0.2, abs=1e-3)
    assert l["selic_media"] == pytest.approx(14.25) and l["cambio_media"] == pytest.approx(5.3)


def test_uso_satelites():
    """Avaliação ex post das sugestões aplicadas: erro do satélite e da base."""
    from qpm.avaliar import resumo_satelites, uso_satelites
    est_r = {"trimestres_proj": ["2026Q4", "2027Q1"], "base": {"DLA_CPI": [4.0, 4.0]}}
    agora = {"trimestres_hist": ["2026Q3", "2026Q4"], "hist": {"DLA_CPI": [3.0, 3.5]}}
    rod = {"rodada": "r", "arquivo": "a", "tunes": [
        {"var": "DLA_CPI", "trimestre": "2026Q4", "valor": 3.4, "motivo": "x",
         "origem": {"satelite": "ipca", "edicao": "2026-11", "modo": "independente"}},
        {"var": "DLA_CPI", "trimestre": "2027Q1", "valor": 5.0, "motivo": "satélite IPCA bottom-up"},
        {"var": "RS", "trimestre": "2026Q4", "valor": 13, "motivo": "Copom"}]}
    ls = uso_satelites(rod, est_r, agora)
    assert len(ls) == 1 and ls[0]["erro_satelite"] == pytest.approx(0.1) and ls[0]["erro_base"] == pytest.approx(-0.5)
    r = resumo_satelites(ls)["ipca"]
    assert r["ganho"] == pytest.approx(0.4)


def test_pib_variante_t1_e_imfnow():
    """t+1 por AR(1) sobre o nowcast e avaliação do IMFNow nos trimestres comuns."""
    import numpy as np
    import pandas as pd
    from satelites.pib import variante
    rng = np.random.default_rng(0)
    tri = pd.period_range("2005Q1", "2026Q3", freq="Q")
    y = np.zeros(len(tri))
    for i in range(1, len(tri)):
        y[i] = 0.3 + 0.4 * y[i - 1] + rng.normal(0, 0.6)
    lin = []
    for t, v in zip(tri, y):
        for mod, pred in [("AR(1)", 0.5), ("bridge v2", v + rng.normal(0, 0.2))]:
            lin.append({"trimestre": f"{t.year}T{t.quarter}", "tipo": "pseudo_oos", "modelo": mod, "meses_info": 3,
                        "pib_qoq_obs": v, "pib_qoq_pred": pred})
    oos = pd.DataFrame(lin)
    t1 = variante.t_mais_1(oos, "bridge v2", 3, 0.8, "2026T4")
    assert t1["trimestre"] == "2027T1" and t1["n"] > 30
    assert t1["rmse"] < t1["rmse_ar2"]           # nowcast bom ajuda o t+1
    imf = {"oos": {m: pd.DataFrame({"origem": [str(t.start_time.date()) for t in tri], "modelo": "x", "melhor_modelo": "x",
                                    "pred": y + 0.1}) for m in (1, 2, 3)},
           "nowcast": pd.DataFrame({"date": ["2026-10-01"], ".pred": [0.4], ".pred_lower": [0.0], ".pred_upper": [0.8]})}
    av = variante.avaliar_imfnow(imf, oos)
    assert av[3]["RMSE"] == pytest.approx(0.1, abs=1e-6) and av[3]["RMSE"] < av[3]["RMSE_AR1"]
    assert variante.nowcast_imfnow(imf, "2026T4")["pib_qoq"] == 0.4
    assert variante.nowcast_imfnow(imf, "2027T1") is None


def test_dado_conhecido_substitui_a_estimativa():
    from blocos.mercado import anual_mercado, ipca_exigido
    tri = [f"{a}Q{k}" for a in (2025, 2026) for k in range(1, 5)]
    s = {"D4L_CPI": [5.0] * 8, "RS": [14.0] * 8, "S": [5.5] * 8}
    con = {"2026": {"selic_fim": 13.75, "cambio_dez": 5.684, "cambio_ate": "2026-12-23"}}
    a25, a26 = anual_mercado(tri, s, con)
    assert a26["selic_fim"] == 13.75 and a26["cambio_dez"] == 5.684 and "cambio_ate" not in a26
    assert a25["selic_fim"] == 14.11 and a26["selic_media"] == 14.0
    ano = {"ano": 2026, "acumulado": 4.47, "faltam": 1, "media": 0.62, "dp": 0.38}
    assert ipca_exigido(5.65, ano) == {"exigido": 1.13, "fora": True}
    assert not ipca_exigido(5.2, ano)["fora"] and ipca_exigido(5.0, dict(ano, faltam=4)) is None


def test_arredondamento_igual_ao_do_navegador():
    from fpas.formato import arredondar, brasileiro
    assert [arredondar(x, 1) for x in (1.45, 5.55, -1.45, 13.75)] == [1.5, 5.6, -1.5, 13.8]
    assert brasileiro(3215.145, 2) == "3.215,15" and brasileiro(5.215, 2) == "5,22"

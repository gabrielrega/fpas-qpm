"""Testes do motor (rodam sem rede). python -m pytest -q"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qpm import congelar, motor, rodada
from qpm import modelo as M

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def sol():
    return motor.resolver(motor.ler_modelo())


PI_META = 100 * np.log(1.03)   # meta do CMN de 3%, contínua


def estado_ss(sol, n=20000):   # dívida volta devagar (autovalor ~0,996)
    x = np.zeros(len(sol.modelo.variaveis))
    x[sol.modelo.idx("D4L_CPI_META")] = PI_META   # passeio aleatório: o nível vem de fora
    for _ in range(n):
        x = sol.c + sol.P @ x
    return x


def test_estado_estacionario(sol):
    m = sol.modelo
    x = estado_ss(sol)
    p = M.PARAMETROS
    assert x[m.idx("D4L_CPI")] == pytest.approx(PI_META, abs=1e-6)
    assert x[m.idx("RR_BAR")] == pytest.approx(p["rrrw_ss"] + p["dz_ss"] + p["prem_ss"], abs=1e-6)
    assert x[m.idx("RS")] == pytest.approx(x[m.idx("RR_BAR")] + PI_META, abs=1e-6)
    assert x[m.idx("L_GDP_GAP")] == pytest.approx(0, abs=1e-8)


def test_choque_monetario(sol):
    """Alta de juros: hiato e inflação caem, câmbio real aprecia."""
    m = sol.modelo
    x = estado_ss(sol)
    e = np.zeros(len(m.choques)); e[m.choques.index("SHK_RS")] = 1.0
    x1 = sol.c + sol.P @ x + sol.Q @ e
    traj = [x1]
    for _ in range(8):
        traj.append(sol.c + sol.P @ traj[-1])
    traj = np.array(traj) - x
    assert traj[0, m.idx("RS")] > 0
    assert traj[0, m.idx("L_Z_GAP")] < 0
    assert traj[2, m.idx("L_GDP_GAP")] < 0
    assert traj[4, m.idx("D4L_CPI")] < 0


def test_tunes_exatos(sol):
    m = sol.modelo
    x = estado_ss(sol)
    tunes = [{"var": "RS", "passo": 1, "valor": 15.0},
             {"var": "D4L_CPI", "passo": 1, "valor": 4.5},
             {"var": "S", "passo": 2, "valor": 5.5},
             {"var": "L_GDP_GAP", "passo": 3, "valor": -1.0}]
    X, _ = motor.projetar(sol, x, 8, tunes)
    ex = lambda v, p: motor.exibir(v, X[p - 1, m.idx("L_S" if v == "S" else v)])
    assert ex("RS", 1) == pytest.approx(15.0, abs=1e-9)
    assert ex("D4L_CPI", 1) == pytest.approx(4.5, abs=1e-9)
    assert ex("S", 2) == pytest.approx(5.5, abs=1e-9)
    assert ex("L_GDP_GAP", 3) == pytest.approx(-1.0, abs=1e-9)


def test_tunes_conflitantes(sol):
    x = estado_ss(sol)
    with pytest.raises(ValueError):
        motor.projetar(sol, x, 4, [{"var": "DLA_CPI", "passo": 1, "valor": 4},
                                   {"var": "D4L_CPI", "passo": 1, "valor": 4}])


def base_simulada(sol, T=60, semente=1):
    """Base sintética simulada pelo próprio modelo, no formato de dados.montar."""
    m = sol.modelo
    rng = np.random.default_rng(semente)
    sig = np.array([M.CHOQUES[s] for s in m.choques])
    x = estado_ss(sol)
    for v in ["L_GDP", "L_GDP_BAR", "L_Z", "L_Z_BAR"]:
        x[m.idx(v)] = 0.0
    x[m.idx("L_S")] = 100 * np.log(5.0)
    linhas = []
    for _ in range(T):
        x = sol.c + sol.P @ x + sol.Q @ (rng.standard_normal(len(sig)) * sig)
        linhas.append(x.copy())
    X = np.array(linhas)
    idx = pd.period_range("2010Q1", periods=T, freq="Q")
    base = pd.DataFrame({v: X[:, m.idx(v)] for v in M.OBSERVAVEIS}, index=idx)
    base["PTAX"] = np.exp(X[:, m.idx("L_S")] / 100)
    return base, X


def test_kalman_recupera_hiato(sol):
    m = sol.modelo
    base, X = base_simulada(sol, T=120)
    _, _, xs = rodada.estimar(base)
    hv, he = X[20:, m.idx("L_GDP_GAP")], xs[20:, m.idx("L_GDP_GAP")]
    assert np.corrcoef(hv, he)[0, 1] > 0.8


@pytest.fixture(scope="module")
def estado(sol):
    base, _ = base_simulada(sol)
    m, s, xs, P0 = rodada.estimar(base, cov_final=True)
    return json.loads(json.dumps(rodada.montar_estado(base, m, s, xs, "2026-01-01", {"fontes": {}}, {}, P0=P0)))


TUNES = [{"var": "RS", "trimestre": None, "valor": 14.75},
         {"var": "D4L_CPI", "trimestre": None, "valor": 4.2},
         {"var": "S", "trimestre": None, "valor": 5.45},
         {"var": "DLA_GDP", "trimestre": "1", "valor": 1.0}]


def _tunes(estado):
    p = estado["trimestres_proj"]
    out = []
    for t, q in zip(TUNES, [p[0], p[0], p[1], p[2]]):
        out.append(dict(t, trimestre=q))
    return out


def test_congelar_valida(estado):
    tunes = _tunes(estado)
    assert congelar.validar(estado, {"tunes": tunes}) == []
    ruim = tunes + [{"var": "DLA_CPI", "trimestre": tunes[1]["trimestre"], "valor": 3}]
    assert congelar.validar(estado, {"tunes": ruim})


@pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")
def test_paridade_python_js(estado, tmp_path):
    """A interface (site/motor.js) precisa dar o mesmo resultado que o
    congelamento em Python."""
    tunes = [dict(x, **({"origem": {"satelite": "copom", "opcao": "A"}} if i == 0 else {})) for i, x in enumerate(_tunes(estado))]
    ano = estado["trimestres_proj"][0][:4]
    estado = dict(estado, mercado_conhecido={"anos": {ano: {"selic_fim": 13.75, "cambio_ate": "x"}, "2024": {"pib": 3.4}}})
    ult = estado["trimestres_hist"][-12:]
    estado["pib_ibge"] = {"nsa": {q: 180 + 2 * i + (i % 4) for i, q in enumerate(ult)}, "bissexto": 1.0}
    serie_py, anual_py, _ = congelar.calcular(estado, tunes)
    (tmp_path / "estado.json").write_text(json.dumps(estado))
    (tmp_path / "tunes.json").write_text(json.dumps(tunes))
    script = f"""
import {{ calcular }} from "{(RAIZ / 'site' / 'motor.js').as_uri()}";
import fs from "fs";
const e = JSON.parse(fs.readFileSync("{tmp_path / 'estado.json'}"));
const t = JSON.parse(fs.readFileSync("{tmp_path / 'tunes.json'}"));
const r = calcular(e, t);
console.log(JSON.stringify({{serie: r.serie, anual: r.anual, mercado: r.mercado, leque: r.leque, decomposicao: r.decomposicao, origens: r.origens}}));
"""
    (tmp_path / "t.mjs").write_text(script)
    out = json.loads(subprocess.check_output(["node", str(tmp_path / "t.mjs")]))
    for k, v in serie_py.items():
        a = np.array(v, float); b = np.array(out["serie"][k], float)
        assert np.allclose(a, b, atol=2e-4), k
    merc_py = congelar.anual_mercado(estado, serie_py)
    assert len(merc_py) == len(out["mercado"])
    assert {l["ano"]: l for l in out["mercado"]}[int(ano)]["selic_fim"] == 13.75
    for a, b in zip(merc_py, out["mercado"]):
        assert set(a) == set(b)
        for k in a:
            assert (a[k] is None and b[k] is None) or a[k] == pytest.approx(b[k], abs=0.011), (a["ano"], k)
    assert len(anual_py) == len(out["anual"])
    for a, b in zip(anual_py, out["anual"]):
        for k in a:
            if a[k] is None:
                assert b[k] is None
            else:
                assert a[k] == pytest.approx(b[k], abs=0.011), (a["ano"], k)
    # Leque e decomposição
    hist_py = congelar.historia(estado, tunes)
    # Efeito por origem: igual ao do painel, e as parcelas somam a parte dos tunes
    assert set(hist_py["origens"]) == set(out["origens"]) and len(hist_py["origens"]) == 2
    for k, o in hist_py["origens"].items():
        for v in o:
            assert np.allclose(o[v], out["origens"][k][v], atol=2e-4), (k, v)
    for v in ("D4L_CPI", "RS", "L_GDP_GAP"):
        soma = sum(np.array(o[v]) for o in hist_py["origens"].values())
        assert np.allclose(soma, sum(np.array(x) for x in hist_py["decomposicao"]["tunes"][v].values()), atol=2e-3), v
    for v, d in hist_py["leque"]["bandas"].items():
        assert np.allclose(d["dp"], out["leque"]["bandas"][v]["dp"], atol=1e-5), v
        for n in ("50", "70", "90"):
            for lado in ("inferior", "superior"):
                assert np.allclose(d[n][lado], out["leque"]["bandas"][v][n][lado], atol=2e-4), (v, n, lado)
    assert len(hist_py["leque"]["anual_dp"]) == len(out["leque"]["anual_dp"])
    for a, b in zip(hist_py["leque"]["anual_dp"], out["leque"]["anual_dp"]):
        assert set(a) == set(b)
        for k in a:
            assert a[k] == pytest.approx(b[k], abs=2e-4), (a["ano"], k)
    for parte in ("inicial", "contrib", "tunes"):
        for v, d in hist_py["decomposicao"][parte].items():
            if parte == "inicial":
                assert np.allclose(d, out["decomposicao"][parte][v], atol=2e-4), (parte, v)
            else:
                for g, x in d.items():
                    assert np.allclose(x, out["decomposicao"][parte][v][g], atol=2e-4), (parte, v, g)


def test_satelite_trimestralizar():
    """Satélite: trimestres anualizados a partir de meses observados e projetados;
    não-núcleo por diferença, consistente com DLA_CPI = w·núcleo + (1−w)·não-núcleo."""
    from satelites.ipca import rodar
    idx = pd.date_range("2015-01-01", "2026-11-01", freq="MS")
    rng = np.random.default_rng(0)
    df = pd.DataFrame({g: 0.3 + 0.1 * rng.standard_normal(len(idx)) for g in ["alim", "ind", "serv", "adm"]}, index=idx)
    df["ipca"] = sum(M.PESOS_GRUPOS[g] * df[g] for g in M.PESOS_GRUPOS)
    fut = pd.date_range("2026-12-01", periods=6, freq="MS")
    mensal = pd.DataFrame({c: 0.4 for c in ["alim", "ind", "serv", "adm", "ipca"]}, index=fut)
    rodar.CACHE_SA = Path("/nao/existe")
    tri, _ = rodar.trimestralizar(df, mensal)
    assert [t["trimestre"] for t in tri] == ["2026Q3", "2026Q4", "2027Q1"]
    assert [t["meses_projetados"] for t in tri] == [0, 1, 3]
    w = M.PARAMETROS["w_x"]
    for t in tri:
        lg = lambda v: 100 * np.log1p(v / 100)
        assert lg(t["DLA_CPI"]) == pytest.approx(w * lg(t["DLA_CPIX"]) + (1 - w) * lg(t["DLA_CPIN"]), abs=2e-3)


def test_avaliacao_ex_post(sol):
    """Decomposição soma o erro; sem revisão de dados, a parcela de dados é zero."""
    from qpm import avaliar
    base, _ = base_simulada(sol, T=70, semente=3)
    corte = base.index[55]
    m, s, xs = rodada.estimar(base.loc[:corte])
    est_r = json.loads(json.dumps(rodada.montar_estado(base.loc[:corte], m, s, xs, "r", {"fontes": {}}, {})))
    m2, s2, xs2 = rodada.estimar(base)
    est_now = json.loads(json.dumps(rodada.montar_estado(base, m2, s2, xs2, "agora", {"fontes": {}}, {})))
    p = est_r["trimestres_proj"]
    tunes = [{"var": "RS", "trimestre": p[0], "valor": 9.0}, {"var": "DLA_GDP", "trimestre": p[1], "valor": 0.5}]
    serie, anual, _ = congelar.calcular(est_r, tunes)
    rod = {"arquivo": "x.resultado.json", "base_vintage": "r", "tunes": tunes, "projecao": serie}
    a = avaliar.avaliar(rod, est_r, est_now, base)
    assert a["status"] == "avaliada" and len(a["trimestres"]) == len(base) - 56
    for v, d in a["variaveis"].items():
        for l in d["linhas"]:
            assert l["erro"] == pytest.approx(l["julgamento"] + l["dados"] + l["modelo_choques"], abs=2e-3)
            assert l["dados"] == pytest.approx(0, abs=2e-3), (v, l)
    # Com revisão do histórico, a parcela de dados aparece
    rev = base.copy()
    rev.loc[base.index[50]:corte, "L_GDP"] += 1.0
    b = avaliar.avaliar(rod, est_r, est_now, rev)
    assert any(abs(l["dados"]) > 0.01 for l in b["variaveis"]["DLA_GDP"]["linhas"])


def test_ordem_vintages():
    from qpm import chave_vintage
    v = ["2026-12-14-10", "2026-12-14", "2026-12-14-2", "2026-12-13", "2027-01-02"]
    assert sorted(v, key=chave_vintage) == ["2026-12-13", "2026-12-14", "2026-12-14-2", "2026-12-14-10", "2027-01-02"]


def test_assinatura_ignora_documentacao(tmp_path):
    """Mudar docstrings ou comentários do modelo não gera vintage nova;
    mudar a calibração gera."""
    orig = (RAIZ / "qpm" / "modelo.py").read_text()
    base = rodada.codigo_sem_documentacao(RAIZ / "qpm" / "modelo.py")
    f = tmp_path / "modelo.py"
    f.write_text('"""outra docstring"""\n# comentário novo\n' + orig.replace('"g3": 0.50,', '"g3": 0.50,  # outro comentário'))
    assert rodada.codigo_sem_documentacao(f) == base
    f.write_text(orig.replace('"g3": 0.50,', '"g3": 0.51,'))
    assert rodada.codigo_sem_documentacao(f) != base


def test_leque_cresce_e_cobre(estado, sol):
    """O desvio-padrão cresce com o horizonte e a faixa contém a trajetória."""
    b = estado["leque_base"]["bandas"]
    for v in ["D4L_CPI", "RS", "L_GDP_GAP"]:
        dp = np.array(b[v]["dp"])
        assert np.all(np.diff(dp[:8]) > -1e-9), v
        base = np.array(estado["base"][v])
        assert np.all(np.array(b[v]["70"]["inferior"]) <= base + 1e-6)
        assert np.all(np.array(b[v]["90"]["superior"]) >= np.array(b[v]["70"]["superior"]) - 1e-9)


def test_leque_bate_com_simulacao(sol):
    """A covariância analítica é a de uma simulação de Monte Carlo."""
    from qpm import leque
    rng = np.random.default_rng(0)
    m = sol.modelo
    n, h, N = len(m.variaveis), 4, 20000
    P0 = np.eye(n) * 0.01
    Sig = leque.covariancias(sol, P0, h)
    sig = np.array([M.CHOQUES[s] for s in m.choques])
    x = rng.normal(size=(N, n)) * 0.1
    for _ in range(h):
        x = x @ sol.P.T + (rng.normal(size=(N, len(sig))) * sig) @ sol.Q.T
    i = m.idx("D4L_CPI")
    assert np.var(x[:, i]) == pytest.approx(Sig[-1, i, i], rel=0.05)


def test_decomposicao_exata(estado, sol):
    """Condições iniciais + contribuições = trajetória, no histórico e na casa."""
    from qpm import decomposicao
    dec = estado["decomposicao"]
    tunes = _tunes(estado)
    for v in dec["variaveis"]:
        soma = np.array(dec["inicial"][v]) + sum(np.array(x) for x in dec["contrib"][v].values())
        hist = np.array(estado["hist"][v][-len(soma):], float)
        conv = motor.exibir(v, soma)
        assert np.allclose(conv, hist, atol=2e-3), v
    hs = congelar.historia(estado, tunes)["decomposicao"]
    serie, _, _ = congelar.calcular(estado, tunes)
    base = estado["base"]
    for v in dec["variaveis"]:
        total = np.array(hs["inicial"][v]) + sum(np.array(x) for x in hs["contrib"][v].values())
        assert np.allclose(motor.exibir(v, total), serie[v], atol=2e-3), v
        # a parte dos tunes é o desvio da casa em relação à base (unidades do modelo)
        desvio = sum(np.array(x) for x in hs["tunes"][v].values())
        bm = np.array(estado["decomposicao_base"]["inicial"][v]) + sum(np.array(x) for x in estado["decomposicao_base"]["contrib"][v].values())
        assert np.allclose(total - bm, desvio, atol=2e-3), v
    assert sorted(sum(M.GRUPOS_CHOQUES.values(), [])) == sorted(M.CHOQUES)


def test_tune_antecipado(estado, sol):
    """Tune antecipado: exato no trimestre, mexe na trajetória antes dele e,
    só com surpresas, a solução conjunta é a mesma do método antigo."""
    p = estado["trimestres_proj"]
    t_s = [{"var": "RS", "trimestre": p[4], "valor": 12.0}]
    t_a = [dict(t_s[0], antecipado=True)]
    s_s, _, _ = congelar.calcular(estado, t_s)
    s_a, _, _ = congelar.calcular(estado, t_a)
    assert s_s["RS"][4] == pytest.approx(12.0, abs=1e-3) and s_a["RS"][4] == pytest.approx(12.0, abs=1e-3)
    assert np.allclose(s_s["D4L_CPI"][:4], estado["base"]["D4L_CPI"][:4], atol=1e-4)   # surpresa: nada antes
    assert not np.allclose(s_a["D4L_CPI"][:4], estado["base"]["D4L_CPI"][:4], atol=1e-3)  # antecipado: expectativas reagem
    # decomposição fecha com choques antecipados
    hs = congelar.historia(estado, t_a)["decomposicao"]
    v = "RS"
    total = np.array(hs["inicial"][v]) + sum(np.array(x) for x in hs["contrib"][v].values())
    assert np.allclose(motor.exibir(v, total), s_a[v], atol=2e-3)
    assert congelar.validar(estado, {"tunes": t_a}) == []


@pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")
def test_paridade_antecipado(estado, tmp_path):
    p = estado["trimestres_proj"]
    tunes = [{"var": "RS", "trimestre": p[2], "valor": 12.5, "antecipado": True},
             {"var": "RS", "trimestre": p[5], "valor": 11.0, "antecipado": True},
             {"var": "D4L_CPI", "trimestre": p[1], "valor": 4.0}]
    serie_py, _, _ = congelar.calcular(estado, tunes)
    dec_py = congelar.historia(estado, tunes)["decomposicao"]
    (tmp_path / "e.json").write_text(json.dumps(estado)); (tmp_path / "t.json").write_text(json.dumps(tunes))
    (tmp_path / "t.mjs").write_text(f"""
import {{ calcular }} from "{(RAIZ / 'site' / 'motor.js').as_uri()}";
import fs from "fs";
const r = calcular(JSON.parse(fs.readFileSync("{tmp_path / 'e.json'}")), JSON.parse(fs.readFileSync("{tmp_path / 't.json'}")));
console.log(JSON.stringify({{serie: r.serie, dec: r.decomposicao}}));
""")
    out = json.loads(subprocess.check_output(["node", str(tmp_path / "t.mjs")]))
    for k, v in serie_py.items():
        assert np.allclose(np.array(v, float), np.array(out["serie"][k], float), atol=2e-4), k
    for v, d in dec_py["tunes"].items():
        for g, x in d.items():
            assert np.allclose(x, out["dec"]["tunes"][v][g], atol=2e-4), (v, g)


def test_bloco_fiscal_estado_estacionario(sol):
    """Dívida, primário e prêmio voltam ao longo prazo; o primário de equilíbrio estabiliza a dívida."""
    m = sol.modelo
    x = estado_ss(sol)
    p = M.PARAMETROS
    assert x[m.idx("DIV")] == pytest.approx(p["div_ss"], abs=1e-4)
    assert x[m.idx("PRIM")] == pytest.approx(p["prim_ss"], abs=1e-4)
    assert x[m.idx("PREM")] == pytest.approx(p["prem_ss"], abs=1e-4)
    assert x[m.idx("IMP")] == pytest.approx(0, abs=1e-6)
    assert x[m.idx("E12")] == pytest.approx(PI_META, abs=1e-4)
    # primário que estabiliza a dívida: d · (r − g)
    assert p["prim_ss"] == pytest.approx(p["div_ss"] / 100 * (x[m.idx("RR_BAR")] - p["g_ss"]), abs=1e-3)


def test_bloco_fiscal_canais(sol):
    """Contração do primário: hiato cai no curto prazo, dívida cai e o prêmio cede."""
    m = sol.modelo
    x0 = estado_ss(sol)
    e = np.zeros(len(m.choques))
    e[m.choques.index("SHK_PRIM")] = 1.0
    X = [sol.c + sol.P @ x0 + sol.Q @ e]
    for _ in range(11):
        X.append(sol.c + sol.P @ X[-1])
    X = np.array(X) - x0
    assert X[0, m.idx("PRIM")] == pytest.approx(1.0, abs=1e-8)
    assert X[0, m.idx("L_GDP_GAP")] < 0          # impulso negativo
    assert X[11, m.idx("DIV")] < 0               # dívida menor
    assert X[0, m.idx("PREM")] < 0               # prêmio cai com o primário acima do de equilíbrio


def test_credibilidade_endogena(sol):
    """Inflação acima da meta percebida puxa a meta percebida para cima."""
    m = sol.modelo
    x0 = estado_ss(sol)
    e = np.zeros(len(m.choques))
    e[m.choques.index("SHK_DLA_CPIN")] = 5.0
    x1 = sol.c + sol.P @ x0 + sol.Q @ e
    x2 = sol.c + sol.P @ x1
    assert x2[m.idx("D4L_CPI_TAR")] > x0[m.idx("D4L_CPI_TAR")] + 1e-4


def test_spread_de_credito(sol):
    """Spread volta à tendência; juro real acima do neutro abre o hiato do spread e aperta a IS."""
    m = sol.modelo
    x0 = estado_ss(sol)
    assert x0[m.idx("SPR_GAP")] == pytest.approx(0, abs=1e-6)
    e = np.zeros(len(m.choques))
    e[m.choques.index("SHK_RS")] = 1.0
    x1 = sol.c + sol.P @ x0 + sol.Q @ e
    assert x1[m.idx("SPR_GAP")] > 0
    e = np.zeros(len(m.choques))
    e[m.choques.index("SHK_SPR_GAP")] = 1.0
    x1 = sol.c + sol.P @ x0 + sol.Q @ e
    assert x1[m.idx("MCI")] == pytest.approx(M.PARAMETROS["b6"], abs=0.02)   # o juro real reage um pouco no mesmo trimestre
    assert x1[m.idx("L_GDP_GAP")] < 0


def test_congelar_vintage_antiga_reproduz_o_gravado():
    """Rodadas congeladas sobre vintages antigas (sem as variáveis e os choques
    criados depois, como o bloco fiscal da 1.10.0) se refazem igual ao gravado.
    Séries que passaram a ser exibidas depois (``L_Z`` e ``L_Z_BAR`` na 1.20.0)
    podem sobrar; as gravadas têm de bater."""
    for res in sorted((RAIZ / "rodadas").glob("*.resultado.json")):
        g = json.loads(res.read_text())
        rod = json.loads(res.with_name(res.name.replace(".resultado.json", ".json")).read_text())
        vint = RAIZ / "vintages" / g["base_vintage"] / "estado.json"
        if not vint.exists():
            continue
        e = json.loads(vint.read_text())
        serie, anual, _ = congelar.calcular(e, rod.get("tunes", []))
        assert set(g["projecao"]) <= set(serie), res.name
        for k, v in g["projecao"].items():
            assert np.allclose(np.array(serie[k], float), np.array(v, float), atol=1e-6, equal_nan=True), (res.name, k)
        h = json.loads(json.dumps(congelar.historia(e, rod.get("tunes", []))))
        for k in ("leque", "decomposicao"):
            if k in g:
                assert h[k] == g[k], (res.name, k)


def test_cunha_do_focus_persistente(sol):
    """A cunha entre o Focus 12 meses e a expectativa do modelo volta a zero
    à taxa rho_e12 na projeção, sem afetar o resto do modelo (ADR 0044)."""
    m = sol.modelo
    x0 = estado_ss(sol)
    x1 = x0.copy(); x1[m.idx("W_E12")] = 1.0
    X0, _ = motor.projetar(sol, x0, 6)
    X1, _ = motor.projetar(sol, x1, 6)
    rho = M.PARAMETROS["rho_e12"]
    assert np.allclose(X1[:, m.idx("W_E12")] - X0[:, m.idx("W_E12")], rho ** np.arange(1, 7))
    assert np.allclose(X1[:, m.idx("E12")] - X0[:, m.idx("E12")], rho ** np.arange(1, 7))
    for v in ["D4L_CPI", "RS", "L_GDP_GAP", "L_S"]:
        assert np.allclose(X1[:, m.idx(v)], X0[:, m.idx(v)]), v


def test_partes_e_motivo_da_vintage(tmp_path):
    """Assinatura por componente e motivo da vintage (ADR 0047)."""
    from qpm import rodada
    a = rodada.partes_da_assinatura("csv1", "")
    assert set(a) == {"dados", "satelites", "codigo"}
    b = rodada.partes_da_assinatura("csv2", "")
    assert a["dados"] != b["dados"] and a["codigo"] == b["codigo"] and a["satelites"] == b["satelites"]
    assert rodada.motivo(b, a) == ["dados"]
    assert rodada.motivo(a, a) == [] and rodada.motivo(a, a, forcada=True) == ["forcada"]
    assert rodada.motivo(a, None) == ["desconhecido"]
    # satélite novo muda só a parte dos satélites
    raiz = tmp_path
    for f in [*rodada.ARQUIVOS_MODELO, "qpm/rodada.py"]:
        (raiz / f).parent.mkdir(parents=True, exist_ok=True)
        (raiz / f).write_text((rodada.RAIZ / f).read_text())
    c = rodada.partes_da_assinatura("csv1", "", raiz=raiz)
    s = raiz / "satelites" / "curva" / "saida"; s.mkdir(parents=True)
    (s / "ultima.json").write_text("{}")
    d = rodada.partes_da_assinatura("csv1", "", raiz=raiz)
    assert rodada.motivo(d, c) == ["satelites"]


def test_assinatura_inclui_o_filtro(tmp_path):
    """Mudar o filtro ou o horizonte em qpm/rodada.py gera vintage; mudar a linha de comando, não."""
    for f in [*rodada.ARQUIVOS_MODELO, "qpm/rodada.py"]:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text((RAIZ / f).read_text())
    antes = rodada.codigo_do_modelo(tmp_path)
    alvo, orig = tmp_path / "qpm" / "rodada.py", (RAIZ / "qpm" / "rodada.py").read_text()
    alvo.write_text(orig.replace("nada a fazer", "nada mudou"))
    assert rodada.codigo_do_modelo(tmp_path) == antes
    for a, b in (("HORIZONTE = 16", "HORIZONTE = 12"), ("Y[:corte, il] = np.nan", "Y[:corte + 1, il] = np.nan")):
        assert a in orig
        alvo.write_text(orig.replace(a, b))
        assert rodada.codigo_do_modelo(tmp_path) != antes


def test_congelar_usa_as_definicoes_da_vintage():
    """Uma vintage antiga aceita só as variáveis dela, com os choques dela."""
    from qpm import congelar
    est = json.loads((RAIZ / "vintages" / "2026-12-13" / "estado.json").read_text())
    q = est["trimestres_proj"][1]
    assert "não é tunável" in congelar.validar(est, {"tunes": [{"var": "L_POIL", "trimestre": q, "valor": 80}]})[0]
    t = [{"var": "D4L_CPI", "trimestre": q, "valor": 5.0}]       # choque que não existe mais no modelo atual
    assert congelar.validar(est, {"tunes": t}) == []
    series, _, choques = congelar.calcular(est, t)
    assert series["D4L_CPI"][1] == pytest.approx(5.0, abs=1e-3) and list(choques) == ["SHK_DLA_CPI"]


def test_rodadas_pendentes(tmp_path):
    from qpm import congelar
    for n in ("a.json", "a.resultado.json", "a.focus.json", "b.json"):
        (tmp_path / n).write_text("{}")
    assert [f.name for f in congelar.pendentes(tmp_path)] == ["b.json"]

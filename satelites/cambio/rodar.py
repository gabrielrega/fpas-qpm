"""Satélite de câmbio do FPAS: quanto da variação do real veio de choques
globais e quanto de domésticos, no contrato comum dos satélites
(`fpas.satelite`).

Uso: ``python -m satelites.cambio.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--cache ARQ] [--draws N] [--forcar]``

Edição nova a cada dia com dado novo (ou, no modo condicionado, a cada casa
nova; ver `satelites.cambio.condicionado`), salvo com ``--forcar``.
"""
from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import cambio_modelo as cm
from . import condicionado as cd
from . import ponte
from . import projecao as pj

PASTA_SAT = Path(__file__).resolve().parent
RAIZ = PASTA_SAT.parent.parent
JANELAS = ["trimestre", "90 dias", "365 dias", "no ano"]
"""Janelas da decomposição, na ordem das colunas."""


def _br(v, d=2):
    return f"{v:+.{d}f}".replace(".", ",").replace("-", "−")


def janelas(fim, ultimo_trimestre_qpm=None):
    """Janelas da decomposição (início exclusivo, fim inclusivo).

    Parameters
    ----------
    fim : pandas.Timestamp
        Último dia com dado.
    ultimo_trimestre_qpm : str, optional
        Último trimestre do histórico do QPM; a janela ``"qpm"`` começa no
        fim dele.

    Returns
    -------
    dict
        ``{nome: (inicio, fim)}``.
    """
    q = pd.Period(fim, freq="Q")
    out = {"trimestre": ((q - 1).end_time.normalize(), fim), "90 dias": (fim - pd.Timedelta(days=90), fim),
           "365 dias": (fim - pd.Timedelta(days=365), fim), "no ano": (pd.Timestamp(f"{fim.year - 1}-12-31"), fim)}
    if ultimo_trimestre_qpm:
        out["qpm"] = (pd.Period(ultimo_trimestre_qpm, freq="Q").end_time.normalize(), fim)
    return out


def validacao(r, dados):
    """Validação externa dos choques de risco com o VIX e o VXEWZ.

    Parameters
    ----------
    r : dict
        Saída de `cambio_modelo.estimar`.
    dados : dict
        Saída de `cambio_modelo.coleta`, com ``vix`` e ``vxewz`` se houver.

    Returns
    -------
    list of list
        ``[teste, correlação, t, n]`` por teste.
    """
    out = []
    ch = pd.DataFrame(r["choques"], index=r["datas"], columns=list(cm.CHOQUES))
    if dados.get("vix") is None:
        return out
    vix = dados["vix"].reindex(ch.index).ffill().diff()
    testes = [("Risco global × ΔVIX", ch["risco_global"], vix)]
    if dados.get("vxewz") is not None:
        rel = (dados["vxewz"] - dados["vix"]).dropna().reindex(ch.index).ffill().diff()
        testes.append(("Risco doméstico × Δ(VXEWZ − VIX)", ch["risco_dom"], rel))
    for nome, a, b in testes:
        d = pd.concat([a, b], axis=1).dropna()
        c = float(d.corr().iloc[0, 1]); n = len(d)
        t = c * np.sqrt((n - 2) / max(1e-12, 1 - c**2))
        out.append([nome, round(c, 3), f"{t:.1f}".replace(".", ","), str(n)])
    return out


def tabelas_projecao(proj):
    """Tabelas e gráfico das opções de projeção.

    Parameters
    ----------
    proj : dict
        ``fundamentos``, ``avaliacao`` e ``opcoes`` (`projecao.fundamentos`,
        `projecao.avaliar` e `projecao.opcoes`).

    Returns
    -------
    tuple
        Lista de tabelas (opções, avaliação fora da amostra e BEER) e o gráfico.
    """
    op, av, F = proj["opcoes"], proj["avaliacao"], proj["fundamentos"]
    aj = op["ajuste"]
    rot = list(pj.OPCOES.values())
    lin = [[str(q)] + [float(np.exp(op[k][i] / 100)) for k in pj.OPCOES] for i, q in enumerate(op["trimestres"])]
    t_op = fs.tabela("Opções de projeção do câmbio", ["Trimestre"] + [r.capitalize() for r in rot], lin,
                     f"R$/US$, média do trimestre. Origem: PTAX de {op['origem']:%d/%m/%Y}; curva prefixada do Tesouro de "
                     f"{op['curva_br']}; fundamentos do BEER até {op['ultimo_tri']}, mantidos no último valor.", 3, "opcoes")
    t_av = fs.tabela("Opções de projeção: avaliação fora da amostra",
                     ["Horizonte (tri)"] + [f"RMSE {r}" for r in rot] + ["p a termo", "p BEER", "p combinação"], av["tabela"],
                     f"RMSE do log da PTAX média do trimestre (≈ %), origens trimestrais de {av['origens'][0]} a "
                     f"{av['origens'][-1]}, BEER reestimado a cada origem; p de Diebold-Mariano (HLN) contra o passeio "
                     "aleatório. Os fundamentos usam as séries de hoje, sem vintages.", 3, "avaliacao_opcoes")
    lb = [[pj.FUNDAMENTOS[c], aj["beta"][c], aj["t"][c]] for c in pj.FUNDAMENTOS]
    lb += [["Correção de erros: α (por trimestre)", aj["alfa"], aj["t_alfa"]],
           ["Meia-vida do desvio (trimestres)", aj["meia_vida"], None],
           ["ADF do resíduo de longo prazo", aj["adf"], None],
           ["R² do MQO dinâmico", aj["r2"], None],
           ["BEER no último trimestre (100·log)", float(aj["beer"].iloc[-1]), None],
           ["Câmbio real no último trimestre (100·log)", float(F["z"].iloc[-1]), None]]
    t_b = fs.tabela("BEER: câmbio real de equilíbrio", ["Termo", "Coeficiente", "t"], lb,
                    f"MQO dinâmico com {pj.K_DOLS} avanço(s) e defasagem(ns) das diferenças, erros HAC, "
                    f"{aj['n']} trimestres. Câmbio real em 100·log (+ = depreciação): coeficiente negativo é "
                    "apreciação quando o fundamento sobe. O valor crítico do ADF para resíduos de cointegração "
                    "com quatro regressores é perto de −4,7 a 5% e −4,4 a 10%.", 3, "beer")
    hist = F["ls"].iloc[-8:]
    xs = [str(q) for q in hist.index] + [str(q) for q in op["trimestres"]]
    nan = [None] * len(op["trimestres"])
    vals = lambda v: [round(float(np.exp(x / 100)), 4) for x in v]
    series = [{"nome": "observado", "valores": vals(hist.values) + nan}]
    cores = {"passeio": "#9aa0a3", "termo": "#2f6fa8", "beer": "#c2571a", "comb": "#3c8d5a"}
    for k, r in pj.OPCOES.items():
        series.append({"nome": r, "valores": [None] * (len(hist) - 1) + vals([hist.values[-1]]) + vals(op[k]),
                       "cor": cores[k], **({"estilo": "tracejado"} if k == "passeio" else {})})
    g = fs.grafico("Câmbio: opções de projeção", xs, series, "R$/US$, média do trimestre", chave="opcoes")
    return [t_op, t_av, t_b], g


def editar(r, dados, estado=None, proj=None):
    """Monta a edição a partir da estimação.

    Parameters
    ----------
    r : dict
        Saída de `cambio_modelo.estimar`.
    dados : dict
        Saída de `cambio_modelo.coleta`.
    estado : dict, optional
        Estado da vintage mais recente do QPM (para o último trimestre e o
        juro neutro).
    proj : dict, optional
        Opções de projeção (ver `tabelas_projecao`); sem elas, a edição só
        tem a decomposição.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    fim = r["datas"][-1]
    jan = {k: tuple(pd.Timestamp(x) for x in v) for k, v in r["janelas_def"].items()}
    rot = {c: v["rotulo"] for c, v in cm.CHOQUES.items()}
    res = {k: cm.resumo_janela(r, *jan[k]) for k in JANELAS}
    lin = []
    for c in cm.CHOQUES:
        lin.append([rot[c]] + [res[k][c] for k in JANELAS])
    glob = [c for c in cm.CHOQUES if c not in cm.DOMESTICOS]
    soma = lambda k, cs: sum(res[k][c] for c in cs)
    lin += [["Global (soma)"] + [soma(k, glob) for k in JANELAS], ["Doméstico (soma)"] + [soma(k, cm.DOMESTICOS) for k in JANELAS],
            ["Drift"] + [res[k]["drift"] for k in JANELAS], ["Variação observada"] + [res[k]["total"] for k in JANELAS]]
    dr = r["janelas"]["trimestre"]["brl"]
    faixa = {c: np.percentile(dr[:, j], [5, 95]) for j, c in enumerate(cm.CHOQUES)}
    tab = fs.tabela("Decomposição da variação do real", ["Choque"] + [j.capitalize() for j in JANELAS], lin,
                    f"% (log); + = apreciação do real. Trimestre desde {jan['trimestre'][0]:%d/%m/%Y}. Média de "
                    f"{len(dr)} sorteios; faixas de 90% no trimestre: "
                    + "; ".join(f"{rot[c]} {_br(a)} a {_br(b)}" for c, (a, b) in faixa.items()) + ".", 2, "brl")
    res10 = {k: cm.resumo_janela(r, *jan[k], var="br10y") for k in JANELAS}
    lin10 = [[rot[c]] + [res10[k][c] for k in JANELAS] for c in cm.CHOQUES]
    lin10 += [["Drift"] + [res10[k]["drift"] for k in JANELAS], ["Variação observada"] + [res10[k]["total"] for k in JANELAS]]
    tab10 = fs.tabela("Decomposição da variação do juro de 10 anos", ["Choque"] + [j.capitalize() for j in JANELAS], lin10,
                      "p.p. Juro prefixado de 10 anos interpolado na curva do Tesouro Direto.", 2, "br10y")
    val = validacao(r, dados)
    tab_val = fs.tabela("Validação externa", ["Teste", "Correlação", "t", "Dias"], val,
                        "Correlação diária entre os choques estruturais médios e as variações dos índices de volatilidade (FRED).", 3, "validacao")

    # gráfico: acumulado em 365 dias, global × doméstico × drift × observado
    a, b = jan["365 dias"]
    i = (r["datas"] > a) & (r["datas"] <= b)
    iv = list(cm.VARIAVEIS).index("brl")
    hd = r["hd"][i, iv, :]
    ig = [list(cm.CHOQUES).index(c) for c in glob]
    idm = [list(cm.CHOQUES).index(c) for c in cm.DOMESTICOS]
    xs = [f"{d:%d/%m/%y}" for d in r["datas"][i]]
    cum = lambda v: [round(float(x), 3) for x in np.cumsum(v)]
    g = fs.grafico("Real: variação acumulada em 365 dias e contribuições", xs, [
        {"nome": "observada", "valores": cum(r["Y"][i, iv])},
        {"nome": "global", "valores": cum(hd[:, ig].sum(1)), "cor": "#2f6fa8"},
        {"nome": "doméstico", "valores": cum(hd[:, idm].sum(1)), "cor": "#c2571a"},
        {"nome": "drift", "valores": cum(r["drift"][i, iv]), "estilo": "tracejado", "cor": "#9aa0a3"},
    ], "% (log), + = apreciação", chave="acumulado")

    passa = len(val) == 2 and all(v[1] > 0 and float(v[2].replace(",", ".")) > 2 for v in val)
    status = "passa" if passa else ("nao_passa" if val else "premissa")
    avaliacao = fav.resumo(ficha["criterio"], status, val, ["Teste", "Correlação", "t", "Dias"], "correlação",
                           f"Taxa de aceitação das rotações: {100 * r['aceitacao']:.2f}%.".replace(".", ","))

    t = res["trimestre"]
    resumo = [f"No trimestre, o real variou {_br(t['total'])}% (+ = apreciação): {_br(soma('trimestre', glob))} p.p. de choques globais, "
              f"{_br(soma('trimestre', cm.DOMESTICOS))} p.p. de domésticos e {_br(t['drift'])} p.p. de drift",
              f"Risco doméstico: {_br(t['risco_dom'])} p.p. no real e {_br(res10['trimestre']['risco_dom'])} p.p. no juro de 10 anos",
              f"Em 365 dias: {_br(res['365 dias']['total'])}%, com {_br(soma('365 dias', glob))} p.p. globais e "
              f"{_br(soma('365 dias', cm.DOMESTICOS))} p.p. domésticos"]

    sug = []
    if estado:
        ut = estado["ultimo_trimestre"]
        q = str(pd.Period(ut, freq="Q") + 1)
        rr = estado["hist"]["RR_BAR"][-1] if "RR_BAR" in estado["hist"] else None
        rd = r["janelas"].get("qpm", {}).get("br10y")
        idx = list(cm.CHOQUES).index("risco_dom")
        sug = ponte.sugestoes(dados["ptax"], q, rr, None if rd is None else rd[:, idx],
                              f"{pd.Period(ut, freq='Q').end_time:%d/%m/%Y}", f"{fim:%d/%m/%Y}")
    tabs, grafs, avisos = [tab, tab10, tab_val], [g], []
    if proj and "opcoes" in proj:
        tp, gp = tabelas_projecao(proj)
        tabs, grafs = tp + tabs, [gp] + grafs
        op, av = proj["opcoes"], proj["avaliacao"]
        h4 = {lin[0]: lin for lin in av["tabela"]}.get(4)
        fim_op = lambda k: f"{float(np.exp(op[k][-1] / 100)):.2f}".replace(".", ",")
        pc = lambda v: f"{v:.1f}".replace(".", ",")
        resumo.append(f"Opções para {op['trimestres'][-1]}: passeio aleatório {fim_op('passeio')}, a termo {fim_op('termo')}, "
                      f"BEER {fim_op('beer')} e combinação {fim_op('comb')} R$/US$")
        if h4:
            resumo.append(f"RMSE fora da amostra em 4 trimestres: passeio {pc(h4[1])}%, a termo {pc(h4[2])}%, "
                          f"BEER {pc(h4[3])}% e combinação {pc(h4[4])}%")
        if estado:
            sug += ponte.sugestoes_opcoes(op, av, f"{op['origem']:%d/%m/%Y}")
    elif proj and "erro" in proj:
        avisos.append(f"Opções de projeção indisponíveis nesta edição: {proj['erro']}")
    informacao = fdados.informacao({k: dados[k] for k in ["ptax", "us10y", "br10y", "sp500", "ibov"]})
    fontes = {k: str(v) for k, v in dados["fontes"].items()}
    if proj and "fontes" in proj:
        fontes.update({k: str(v) for k, v in proj["fontes"].items()})
    return fs.edicao(ficha, f"{fim:%Y-%m-%d}", "independente", {"ultimo": f"{fim:%Y-%m-%d}"}, resumo, tabs, grafs,
                     avaliacao, sug, informacao, fontes, avisos,
                     {"janelas": {k: [str(jan[k][0].date()), str(jan[k][1].date())] for k in JANELAS},
                      "brl": {k: {c: round(v, 4) for c, v in res[k].items()} for k in JANELAS},
                      "br10y": {k: {c: round(v, 4) for c, v in res10[k].items()} for k in JANELAS},
                      "vintage": estado["vintage"] if estado else None, "aceitacao": r["aceitacao"], "validacao": val, "amostra": [str(r["datas"][0].date()), str(fim.date())],
                      **({"opcoes": dados_opcoes(proj)} if proj and "opcoes" in proj else {})},
                     origem=f"dados até {fim:%d/%m/%Y}")


def dados_opcoes(proj):
    """Registro das opções de projeção na edição (trajetórias, BEER e avaliação).

    Parameters
    ----------
    proj : dict
        Ver `tabelas_projecao`.

    Returns
    -------
    dict
        ``trimestres``, uma lista de R$/US$ por opção, ``beer`` (nível,
        banda, coeficientes) e ``avaliacao`` (tabela e origens).
    """
    op, av, aj = proj["opcoes"], proj["avaliacao"], proj["opcoes"]["ajuste"]
    return {"origem": f"{op['origem']:%Y-%m-%d}", "trimestres": [str(q) for q in op["trimestres"]],
            **{k: [round(float(np.exp(v / 100)), 4) for v in op[k]] for k in pj.OPCOES},
            "beer": {"nivel": round(op["beer_nivel"], 4), "banda": [round(float(x), 4) for x in op["beer_banda"]],
                     "beta": {k: round(v, 4) for k, v in aj["beta"].items()}, "alfa": round(aj["alfa"], 4),
                     "adf": round(aj["adf"], 3), "ultimo_tri": op["ultimo_tri"]},
            "avaliacao": {"tabela": av["tabela"], "origens": [av["origens"][0], av["origens"][-1]]}}


def projetar(dados, estado_dir):
    """Opções de projeção a partir da base da vintage mais recente.

    Parameters
    ----------
    dados : dict
        Saída de `cambio_modelo.coleta` mais ``proj`` (`projecao.coleta`).
    estado_dir : pathlib.Path
        Pasta da vintage (com ``base.csv``).

    Returns
    -------
    dict
        ``fundamentos``, ``avaliacao``, ``opcoes`` e ``fontes``; ou ``erro``
        (texto) se algo faltar.
    """
    try:
        base = pd.read_csv(estado_dir / "base.csv", index_col=0)
        F = pj.fundamentos(dados["proj"], base)
        return {"fundamentos": F, "avaliacao": pj.avaliar(F, dados["proj"], dados["ptax"]),
                "opcoes": pj.opcoes(F, dados["proj"], dados["ptax"]), "fontes": dados["proj"]["fontes"]}
    except Exception as e:  # noqa: BLE001 - a decomposição sai mesmo sem as opções
        return {"erro": f"{type(e).__name__}: {e}"}


def main(argv=None):
    """Roda o satélite de câmbio e grava a edição.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando (`fpas.satelite.argumentos` mais
        ``--cache``, arquivo para guardar ou reaproveitar a coleta, e
        ``--draws``).

    Returns
    -------
    int
        Código de saída.
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    ap = fs.argumentos(ficha["nome"], ficha)
    ap.add_argument("--cache", default="")
    ap.add_argument("--draws", type=int, default=cm.DRAWS)
    a = ap.parse_args(argv)
    from qpm import chave_vintage
    vs = sorted((p for p in (RAIZ / "vintages").glob("*") if (p / "estado.json").exists()), key=lambda p: chave_vintage(p.name))
    if a.modo == "condicionado":
        casa, casa_nome = fs.casa_vigente(a.casa)
        d = pj.coleta()
        ptax, _ = fdados.com_copia("sgs_1", lambda: fdados.sgs_janelas(1, "2007-11-02"), "BCB SGS 1")
        F = pj.fundamentos(d, pd.read_csv(vs[-1] / "base.csv", index_col=0))
        fs.gravar(PASTA_SAT, cd.editar(cd.calcular(F, d, ptax, casa), ficha, casa_nome, vs[-1].name), a.forcar, a.saida)
        return 0
    if a.cache and Path(a.cache).exists():
        dados = pickle.loads(Path(a.cache).read_bytes())
    else:
        dados = cm.coleta()
        for k, c in [("vix", "VIXCLS"), ("vxewz", "VXEWZCLS")]:
            try:
                dados[k], dados["fontes"][k.upper()] = fdados.serie_fred(c)
            except Exception as e:  # noqa: BLE001 - só a validação depende delas
                dados[k] = None; dados["fontes"][k.upper()] = f"indisponível ({e})"
        try:
            dados["proj"] = pj.coleta()
        except Exception as e:  # noqa: BLE001 - só as opções de projeção dependem delas
            dados["proj"] = None; dados["fontes"]["Opções de projeção"] = f"indisponível ({e})"
        if a.cache:
            Path(a.cache).write_bytes(pickle.dumps(dados))
    pn = cm.painel(dados)
    estado = json.loads((vs[-1] / "estado.json").read_text()) if vs else None
    jan = janelas(pn.index[-1], estado["ultimo_trimestre"] if estado else None)
    r = cm.estimar(pn, draws=a.draws, janelas=jan)
    proj = projetar(dados, vs[-1]) if vs and dados.get("proj") else None
    fs.gravar(PASTA_SAT, editar(r, dados, estado, proj), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Satélite de câmbio do FPAS: quanto da variação do real veio de choques
globais e quanto de domésticos, no contrato comum dos satélites
(`fpas.satelite`).

Uso: ``python -m satelites.cambio.rodar [--saida DIR] [--cache ARQ] [--draws N] [--forcar]``

Edição nova a cada dia com dado novo, salvo com ``--forcar``.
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
from . import ponte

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


def editar(r, dados, estado=None):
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
    informacao = fdados.informacao({k: dados[k] for k in ["ptax", "us10y", "br10y", "sp500", "ibov"]})
    fontes = {k: str(v) for k, v in dados["fontes"].items()}
    return fs.edicao(ficha, f"{fim:%Y-%m-%d}", "independente", {"ultimo": f"{fim:%Y-%m-%d}"}, resumo, [tab, tab10, tab_val], [g],
                     avaliacao, sug, informacao, fontes, [],
                     {"janelas": {k: [str(jan[k][0].date()), str(jan[k][1].date())] for k in JANELAS},
                      "brl": {k: {c: round(v, 4) for c, v in res[k].items()} for k in JANELAS},
                      "br10y": {k: {c: round(v, 4) for c, v in res10[k].items()} for k in JANELAS},
                      "aceitacao": r["aceitacao"], "validacao": val, "amostra": [str(r["datas"][0].date()), str(fim.date())]},
                     origem=f"dados até {fim:%d/%m/%Y}")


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
    if a.cache and Path(a.cache).exists():
        dados = pickle.loads(Path(a.cache).read_bytes())
    else:
        dados = cm.coleta()
        for k, c in [("vix", "VIXCLS"), ("vxewz", "VXEWZCLS")]:
            try:
                dados[k], dados["fontes"][k.upper()] = fdados.serie_fred(c)
            except Exception as e:  # noqa: BLE001 - só a validação depende delas
                dados[k] = None; dados["fontes"][k.upper()] = f"indisponível ({e})"
        if a.cache:
            Path(a.cache).write_bytes(pickle.dumps(dados))
    pn = cm.painel(dados)
    from qpm import chave_vintage
    vs = sorted((p for p in (RAIZ / "vintages").glob("*") if (p / "estado.json").exists()), key=lambda p: chave_vintage(p.name))
    estado = json.loads((vs[-1] / "estado.json").read_text()) if vs else None
    jan = janelas(pn.index[-1], estado["ultimo_trimestre"] if estado else None)
    r = cm.estimar(pn, draws=a.draws, janelas=jan)
    fs.gravar(PASTA_SAT, editar(r, dados, estado), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

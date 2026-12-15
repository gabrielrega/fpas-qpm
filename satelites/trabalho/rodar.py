"""Satélite de mercado de trabalho do FPAS: desemprego, ocupação e massa
salarial nos próximos 12 meses, no contrato comum dos satélites
(`fpas.satelite`).

Uso: ``python -m satelites.trabalho.rodar [--saida DIR] [--forcar]``

Edição nova quando sai uma PNAD Contínua ou um Novo Caged, salvo com
``--forcar``. Não sugere tunes ao QPM.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import trabalho_modelo as tm

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


def editar(df, fontes, p, coef, proj, aval):
    """Monta a edição.

    Parameters
    ----------
    df : pandas.DataFrame
        Séries originais (`trabalho_modelo.coleta`).
    fontes : dict
        Fonte efetiva de cada série.
    p : pandas.DataFrame
        Séries preparadas (`trabalho_modelo.preparar`).
    coef : dict
        Coeficientes (`trabalho_modelo.estimar`).
    proj : pandas.DataFrame
        Projeção mensal (`trabalho_modelo.projetar`).
    aval : dict
        Avaliação (`trabalho_modelo.avaliar`).

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    origem = p["u"].dropna().index[-1]
    caged = df["caged"].dropna().index[-1]
    serie_m = pd.concat([p["m"].dropna(), proj["m"]])
    yoy = (serie_m / serie_m.shift(12) - 1) * 100
    lin = [[f"{d:%m/%Y}", r["u"], r["n"] / 1000, r["w"], round(float(yoy.get(d, np.nan)), 2)] for d, r in proj.iterrows()]
    tab_m = fs.tabela("Projeção mensal (dessazonalizada)", ["Mês", "Desocupação (%)", "Ocupados (milhões)", "Rendimento real (R$)",
                                                           "Massa real, 12 meses (%)"], lin,
                      "Trimestre móvel terminado no mês. Dessazonalização própria (fatores mensais nas variações, sem 2020–21).", 2, "mensal")
    u_all = pd.concat([p["u"].dropna(), proj["u"]])
    tri = u_all.groupby(u_all.index.to_period("Q")).agg(["mean", "count"])
    tri = tri[(tri["count"] == 3) & (tri.index >= origem.to_period("Q") - 1)]
    tab_t = fs.tabela("Desocupação por trimestre", ["Trimestre", "Média (%)"],
                      [[f"{q.year}T{q.quarter}", round(float(v), 2)] for q, v in tri["mean"].items()],
                      "Média dos meses dessazonalizados; o trimestre civil é o trimestre móvel do último mês.", 2, "trimestres")
    n_all = pd.concat([p["n"].dropna(), proj["n"]])
    anos = sorted({d.year for d in proj.index})
    lin_a = []
    for a in anos:
        um = u_all[u_all.index.year == a]
        if len(um) == 12:
            lin_a.append([str(a), round(float(um.mean()), 2), round(float((n_all[n_all.index.year == a].mean() / n_all[n_all.index.year == a - 1].mean() - 1) * 100), 2),
                          round(float((serie_m[serie_m.index.year == a].mean() / serie_m[serie_m.index.year == a - 1].mean() - 1) * 100), 2)])
    tab_a = fs.tabela("Anual", ["Ano", "Desocupação média (%)", "Ocupação (%)", "Massa real (%)"], lin_a,
                      "Variações da média anual.", 2, "anual")
    rot = ["constante", "Δu(t−1)", "Δu(t−2)", "emprego formal"]
    tab_c = fs.tabela("Equação da desocupação", ["Termo", "Coeficiente"], [[r, round(float(b), 3)] for r, b in zip(rot, coef["u"][0])],
                      f"Desvio do resíduo: {_br(coef['u'][1], 3)} p.p. por mês.", 3, "coeficientes")
    hist = p["u"].dropna().iloc[-36:]
    x = [f"{d:%m/%y}" for d in hist.index] + [f"{d:%m/%y}" for d in proj.index]
    nh = len(hist)
    g = fs.grafico("Taxa de desocupação, dessazonalizada", x, [
        {"nome": "observada", "valores": [round(float(v), 2) for v in hist] + [None] * len(proj)},
        {"nome": "projeção", "valores": [None] * (nh - 1) + [round(float(hist.iloc[-1]), 2)] + [round(float(v), 2) for v in proj["u"]], "cor": "#c2571a"},
    ], "%", chave="desocupacao")
    passa = all(aval[h]["modelo"] < min(aval[h]["passeio"], aval[h]["sem_caged"]) for h in (3, 6) if h in aval)
    avaliacao = fav.resumo(ficha["criterio"], "passa" if passa else "nao_passa",
                           [[f"{h} {'mês' if h == 1 else 'meses'}", v["modelo"], v["sem_caged"], v["passeio"], v["n"]] for h, v in aval.items()],
                           ["Horizonte", "Com Caged", "Sem Caged", "Passeio aleatório", "Origens"], "RMSE da desocupação SA, p.p.",
                           "Pseudo-fora da amostra desde 2016, sem alvos em 2020–21; o Caged depois da origem não é usado.")
    fim = proj.iloc[-1]
    resumo = [f"Desocupação dessazonalizada de {_br(p['u'].dropna().iloc[-1])}% em {origem:%m/%Y} "
              f"(sem ajuste: {_br(df['desocupacao'].dropna().iloc[-1])}%)",
              f"Em {proj.index[-1]:%m/%Y}: {_br(fim['u'])}%, com {_br(fim['n'] / 1000)} milhões de ocupados",
              f"Massa de rendimento real: {_br(yoy.iloc[-1])}% em 12 meses em {proj.index[-1]:%m/%Y}",
              f"Emprego formal (Caged) até {caged:%m/%Y}: {_br(p['g'].dropna().iloc[-1], 2)}% ao mês na média de 3 meses"]
    informacao = fdados.informacao({k: df[k] for k in df})
    chave = {"pnad": f"{origem:%Y-%m}", "caged": f"{caged:%Y-%m}"}
    return fs.edicao(ficha, f"{origem:%Y-%m}", "independente", chave, resumo, [tab_m, tab_t, tab_a, tab_c], [g], avaliacao, [],
                     informacao, {k: str(v) for k, v in fontes.items()}, [],
                     {"mensal": {f"{d:%Y-%m}": {k: round(float(v), 3) for k, v in r.items()} for d, r in proj.iterrows()},
                      "trimestral": {f"{q.year}Q{q.quarter}": round(float(v), 3) for q, v in tri["mean"].items()},
                      "avaliacao": aval}, origem=f"PNAD até {origem:%m/%Y}; Caged até {caged:%m/%Y}")


def main(argv=None):
    """Roda o satélite de mercado de trabalho e grava a edição.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando (`fpas.satelite.argumentos`).

    Returns
    -------
    int
        Código de saída.
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    a = fs.argumentos(ficha["nome"], ficha).parse_args(argv)
    df, fontes = tm.coleta()
    p = tm.preparar(df)
    coef = tm.estimar(p)
    proj = tm.projetar(p, coef)
    aval = tm.avaliar(p)
    fs.gravar(PASTA_SAT, editar(df, fontes, p, coef, proj, aval), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

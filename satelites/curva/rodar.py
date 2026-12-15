"""Satélite de curva de juros do FPAS: curvas prefixada e real do Tesouro
Direto pelo Nelson-Siegel, prêmio de prazo em relação à Selic esperada no
Focus e inflação implícita, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.curva.rodar [--saida DIR] [--forcar]``

O satélite mede; não sugere tunes. O prêmio de prazo vai para o bloco a
jusante de juros de mercado (`blocos.juros_mercado`).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import satelite as fs

from . import curva_modelo as cv

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=2):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def calcular(D):
    """Ajusta as curvas, mede o prêmio e avalia.

    Parameters
    ----------
    D : dict
        Saída de `curva_modelo.coleta`.

    Returns
    -------
    dict
        Fatores, taxas e prêmios por mês, e a avaliação.
    """
    F = cv.ajustar(D["td"], cv.PRE)
    R = cv.ajustar(D["td"], cv.REAL)
    pre = cv.taxas(F, cv.PRAZOS_PRE)
    real = cv.taxas(R, cv.PRAZOS_REAL)
    P = cv.premios(pre, D["focus"], D["selic"])
    return {"F": F, "R": R, "pre": pre, "real": real, "P": P, "aval": cv.avaliar(F)}


def editar(X, D, ficha):
    """Monta a edição.

    Parameters
    ----------
    X : dict
        Resultados de `calcular`.
    D : dict
        Coleta.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    F, pre, real, P = X["F"], X["pre"], X["real"], X["P"]
    m = pre.index[-1]
    dia = pd.Timestamp(D["td"]["data"].max())
    origem = f"{dia:%d/%m/%Y}"
    Pd = P.dropna()
    medias = {f"{p:g}a": float(Pd[f"premio_{p:g}a"].mean()) for p in cv.PRAZOS_PRE}

    linhas = []
    for p in cv.PRAZOS_PRE:
        c = f"{p:g}a"
        linhas.append([f"{p} {'ano' if p == 1 else 'anos'}", round(float(pre.loc[m, c]), 2), round(float(P.loc[m, f"esp_{c}"]), 2),
                       round(float(P.loc[m, f"premio_{c}"]), 2), round(medias[c], 2)])
    tab_pre = fs.tabela("Curva prefixada e prêmio de prazo", ["Prazo", "Taxa (% a.a.)", "Selic média esperada (Focus)", "Prêmio (p.p.)",
                                                              "Prêmio médio desde 2010"], linhas,
                        f"Nelson-Siegel nos prefixados do Tesouro Direto (LTN e NTN-F) em {origem}. Selic esperada: meta atual e medianas de "
                        "fim de ano do Focus, interpoladas por mês. Prêmio = taxa − Selic esperada (aproximação aritmética).", 2, "pre")
    lin_r = []
    mr = real.index[-1]
    for p in cv.PRAZOS_REAL:
        c = f"{p:g}a"
        lin_r.append([f"{p} anos", round(float(real.loc[mr, c]), 2)])
    imp = []
    for p in (2, 5):
        c = f"{p}a"
        if c in pre.columns and c in real.columns:
            bi = float(cv.implicita(pre.loc[m, c], real.loc[mr, c]))
            imp.append([f"{p} anos", round(float(pre.loc[m, c]), 2), round(float(real.loc[mr, c]), 2), round(bi, 2),
                        round(cv.ipca_esperado(D["focus"], m, p), 2)])
    tab_real = fs.tabela("Curva real (IPCA+)", ["Prazo", "Taxa real (% a.a.)"], lin_r,
                         "Nelson-Siegel nas NTN-B e NTN-B Principal do Tesouro Direto.", 2, "real")
    tab_imp = fs.tabela("Inflação implícita", ["Prazo", "Prefixada", "Real", "Implícita", "IPCA esperado (Focus)"], imp,
                        "Implícita = (1 + prefixada)/(1 + real) − 1, % a.a. A diferença para o Focus inclui o prêmio de risco de inflação.",
                        2, "implicita")
    av = X["aval"]
    tab_av = fs.tabela("Projeção da curva fora da amostra", ["Horizonte", "Prazo", "Nelson-Siegel dinâmico", "Passeio aleatório", "Origens"],
                       [[f"{h} meses", p, v["modelo"], v["passeio"], v["n"]] for h, d in av.items() for p, v in d.items()],
                       "RMSE da taxa, p.p., origens mensais desde 2014. O Nelson-Siegel dinâmico (AR(1) dos fatores) perde para o passeio "
                       "aleatório: o satélite mede a curva, não a projeta.", 3, "avaliacao")

    h = pre.iloc[-36:]
    g1 = fs.grafico("Taxas prefixadas", [str(q) for q in h.index],
                    [{"nome": c, "valores": [round(float(v), 2) for v in h[c]]} for c in h.columns], "% a.a.", "Nelson-Siegel, fim do mês.",
                    chave="pre")
    hp = P.iloc[-60:]
    g2 = fs.grafico("Prêmio de prazo", [str(q) for q in hp.index],
                    [{"nome": f"{p:g} {'ano' if p == 1 else 'anos'}", "valores": [None if pd.isna(v) else round(float(v), 2) for v in hp[f"premio_{p:g}a"]]}
                     for p in (1, 2, 5)], "p.p.", "Taxa prefixada menos a Selic média esperada no Focus.", chave="premio")
    meses = [m - 12, m - 6, m]
    tau = np.linspace(0.5, 10, 20)
    L = cv.cargas(tau)
    g3 = fs.grafico("Curva prefixada", [_br(t, 1) for t in tau],
                    [{"nome": str(q), "valores": [round(float(v), 2) for v in L @ F.loc[q, ["nivel", "inclinacao", "curvatura"]].values]}
                     for q in meses if q in F.index], "% a.a.", "Prazo em anos.", chave="curva")

    erro12 = float(F["erro"].iloc[-12:].mean())
    status = "passa" if erro12 < 0.15 else "nao_passa"
    avaliacao = fav.resumo(ficha["criterio"], status,
                           [["Prefixada", round(erro12, 3), int(F["n"].iloc[-1])],
                            ["Real", round(float(X["R"]["erro"].iloc[-12:].mean()), 3), int(X["R"]["n"].iloc[-1])]],
                           ["Curva", "Erro médio do ajuste (p.p., 12 meses)", "Títulos no último mês"], "ajuste do Nelson-Siegel",
                           "O satélite mede a curva e o prêmio; a tentativa de projetar (Nelson-Siegel dinâmico, prêmio como previsor) "
                           "perdeu para o passeio aleatório fora da amostra.")
    p2, p5 = float(P.loc[m, "premio_2a"]), float(P.loc[m, "premio_5a"])
    resumo = [f"Prefixado de {_br(float(pre.loc[m, '1a']))}% em 1 ano, {_br(float(pre.loc[m, '2a']))}% em 2 e {_br(float(pre.loc[m, '5a']))}% "
              f"em 5 ({origem})",
              f"Prêmio de prazo de {_br(p2)} p.p. em 2 anos e {_br(p5)} p.p. em 5 anos, contra médias de {_br(medias['2a'])} e "
              f"{_br(medias['5a'])} desde 2010",
              ]
    if imp:
        resumo.append(f"Inflação implícita de {_br(imp[-1][3])}% em 5 anos, contra {_br(imp[-1][4])}% no Focus; juro real de "
                      f"{_br(float(real.loc[mr, '5a']))}% em 5 anos")
    dados = {"mes": str(m), "taxas_pre": {c: round(float(pre.loc[m, c]), 3) for c in pre.columns},
             "taxas_real": {c: round(float(real.loc[mr, c]), 3) for c in real.columns},
             "premio": {f"{p:g}a": round(float(P.loc[m, f"premio_{p:g}a"]), 3) for p in cv.PRAZOS_PRE},
             "premio_medio": {k: round(v, 3) for k, v in medias.items()},
             "fatores": {k: round(float(F.loc[m, k]), 4) for k in ("nivel", "inclinacao", "curvatura")},
             "avaliacao": {str(k): v for k, v in av.items()}}
    info = {"tesouro_direto": {"ultimo": str(dia.date()), "n": int(len(D["td"]))}}
    return fs.edicao(ficha, f"{dia:%Y-%m-%d}", "independente", {"dia": str(dia.date())}, resumo, [tab_pre, tab_real, tab_imp, tab_av],
                     [g1, g2, g3], avaliacao, [], info, {k: str(v) for k, v in D["fontes"].items()}, [], dados,
                     origem=f"Tesouro Direto em {origem}")


def main(argv=None):
    """Roda o satélite de curva e grava a edição.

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
    D = cv.coleta()
    fs.gravar(PASTA_SAT, editar(calcular(D), D, ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

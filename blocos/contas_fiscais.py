"""Bloco a jusante de contas fiscais: juros nominais e resultado nominal a
partir do primário, da dívida bruta e da Selic da projeção (ADR 0036).

O primário (``PRIM_T``) e a dívida bruta (``DIV``) já saem do modelo central
desde a 1.10.0; o bloco acrescenta os juros nominais em 12 meses, pela taxa
implícita histórica em relação à Selic, e o resultado nominal. Não volta para
a projeção.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import dados as fdados

PREMISSAS = Path(__file__).resolve().parent.parent / "satelites" / "fiscal" / "premissas.toml"
"""Metas da LDO (as mesmas do satélite fiscal), mostradas ao lado da projeção."""

JANELA = 8
"""Trimestres usados para estimar a razão entre os juros e a conta dívida × Selic."""


def _fim_tri(s):
    s = s.copy()
    s.index = pd.DatetimeIndex(s.index).to_period("M")
    q = s.groupby(s.index.asfreq("Q")).agg(["last", "count"])
    return q["last"].where(q["count"] == 3).dropna()


def _media_tri(s):
    s = s.copy()
    s.index = pd.DatetimeIndex(s.index).to_period("M")
    q = s.groupby(s.index.asfreq("Q")).agg(["mean", "count"])
    return q["mean"].where(q["count"] == 3).dropna()


def montar_insumos(nfsp_nom, nfsp_prim, dbgg, selic, metas=None, fontes=None):
    """Insumos a partir das séries mensais.

    Parameters
    ----------
    nfsp_nom, nfsp_prim : pandas.Series
        NFSP nominal e primária do setor público consolidado em 12 meses, % do
        PIB, mensais (+ = déficit; SGS 5727 e 5793).
    dbgg : pandas.Series
        Dívida bruta do governo geral, % do PIB, mensal (SGS 13762).
    selic : pandas.Series
        Selic efetiva, média do mês, % a.a. (SGS 4189).
    metas : dict, optional
        Meta do governo central por ano, % do PIB.
    fontes : dict, optional
        Fonte efetiva de cada série.

    Returns
    -------
    dict
        ``k`` (juros em 12 meses ÷ (dívida média dos 4 trimestres anteriores ×
        Selic média dos últimos 4 trimestres ÷ 100), média dos últimos
        `JANELA` trimestres), ``janela``, ``juros`` (histórico recente dos
        juros nominais em 12 meses, % do PIB, por trimestre), ``ultimo``,
        ``meta_gc`` e ``fontes``.
    """
    juros = _fim_tri(nfsp_nom) - _fim_tri(nfsp_prim)
    d = _fim_tri(dbgg)
    i = _media_tri(selic)
    x = pd.DataFrame({"juros": juros, "dmed": d.shift(1).rolling(4).mean(), "imed": i.rolling(4).mean()}).dropna()
    r = (x["juros"] / (x["dmed"] * x["imed"] / 100)).iloc[-JANELA:]
    return {"k": round(float(r.mean()), 4), "janela": [str(r.index[0]), str(r.index[-1])],
            "juros": {str(q): round(float(v), 3) for q, v in juros.dropna().iloc[-8:].items()},
            "ultimo": str(juros.dropna().index[-1]), "meta_gc": {str(a): v for a, v in (metas or {}).items()},
            "fontes": fontes or {}}


def insumos():
    """Baixa as séries do SGS e monta os insumos (`montar_insumos`).

    Returns
    -------
    dict
        Insumos do bloco.
    """
    s, f = {}, {}
    for nome, cod in {"nfsp_nom": 5727, "nfsp_prim": 5793, "dbgg": 13762, "selic": 4189}.items():
        s[nome], f[nome] = fdados.serie_sgs(cod)
    metas = None
    if PREMISSAS.exists():
        metas = {int(a): float(v) for a, v in tomllib.loads(PREMISSAS.read_text())["ldo"]["meta_gc"].items()}
    return montar_insumos(s["nfsp_nom"], s["nfsp_prim"], s["dbgg"], s["selic"], metas, f)


def projetar(ins, trimestres_hist, trimestres_proj, hist, proj, pib_nominal=None):
    """Contas fiscais sobre uma projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_hist, trimestres_proj : list of str
        Trimestres do histórico e da projeção.
    hist, proj : dict of list
        Séries exibidas (usa ``PRIM_T``, primário em 12 meses, % do PIB;
        ``DIV``, dívida bruta, % do PIB; ``RS``, Selic, % a.a.).
    pib_nominal : list of dict, optional
        Saída do bloco `blocos.pib_nominal` (``ano``, ``pib_nominal`` em R$
        bilhões), para o primário em reais.

    Returns
    -------
    dict
        ``trimestral`` (``trimestres``, ``primario``, ``juros``, ``nominal`` e
        ``divida``, % do PIB; resultado nominal com + = superávit) e ``anual``
        (4º trimestre de cada ano: as mesmas contas, ``meta_gc`` e
        ``primario_rs``, R$ bilhões), ou ``{}`` sem ``PRIM_T``/``DIV``.
    """
    if "PRIM_T" not in proj or "DIV" not in proj:
        return {}
    comb = lambda v: np.array([np.nan if x is None else x for x in hist[v] + proj[v]], float)  # noqa: E731
    p, d, i = comb("PRIM_T"), comb("DIV"), comb("RS")
    n0 = len(trimestres_hist)
    juros = []
    for t in range(n0, n0 + len(trimestres_proj)):
        juros.append(ins["k"] * np.nanmean(d[t - 4:t]) * np.nanmean(i[t - 3:t + 1]) / 100)
    juros = np.array(juros)
    pp, dp = p[n0:], d[n0:]
    nominal = pp - juros
    r = lambda a: [round(float(x), 3) for x in a]  # noqa: E731
    pn = {l["ano"]: l.get("pib_nominal") for l in (pib_nominal or [])}
    anual = []
    for k, q in enumerate(trimestres_proj):
        if q.endswith("Q4"):
            a = int(q[:4])
            linha = {"ano": a, "primario": round(float(pp[k]), 3), "juros": round(float(juros[k]), 3),
                     "nominal": round(float(nominal[k]), 3), "divida": round(float(dp[k]), 2),
                     "meta_gc": ins.get("meta_gc", {}).get(str(a))}
            if pn.get(a):
                linha["primario_rs"] = round(float(pp[k]) / 100 * pn[a], 1)
            anual.append(linha)
    return {"trimestral": {"trimestres": list(trimestres_proj), "primario": r(pp), "juros": r(juros), "nominal": r(nominal), "divida": r(dp)},
            "anual": anual}

r"""Modelo do satélite de serviços e salários: curva de Phillips dos serviços.

Trimestral, dessazonalizado:

.. math:: \pi^s_t = c + \rho\,\pi^s_{t-1} + a_1\,\pi^{s,4}_{t-1} + a_2\,E_{t-1} + a_3\,g_{t-1} + a_4\,\hat u_{t-1} + a_5\,w_t

com :math:`\pi^{s,4}` a média dos serviços em 4 trimestres, :math:`E` o IPCA
esperado para 12 meses (Focus), :math:`g` o IGP-M em 12 meses (aluguéis e
contratos), :math:`\hat u` a desocupação menos a média dela em 5 anos e
:math:`w` o salário mínimo em 4 trimestres. A projeção do satélite é a média
simples desta equação e dos serviços do satélite de IPCA (ADR 0067).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as D
from satelites import precos_comum as pc

SGS = {"igpm": 189, "minimo": 1619, "desocupacao": 24369, "rendimento": 24382, "ipca": 433}
"""IGP-M (% ao mês), salário mínimo (R$), desocupação (%), rendimento real
habitual (R$) e IPCA (% ao mês)."""

XS = {"serv4": [1], "exp": [1], "igpm12": [1], "hiato_u": [1], "minimo4": [0]}
"""Explicativas e defasagens."""

ROTULOS_X = {"serv4": "Serviços em 4 trimestres (%)", "exp": "IPCA esperado em 12 meses (%)", "igpm12": "IGP-M em 12 meses (%)",
             "hiato_u": "Desocupação menos a média de 5 anos (p.p.)", "minimo4": "Salário mínimo em 4 trimestres (%)"}
"""Nomes das explicativas."""


def desocupacao_longa(pnad):
    """Desocupação trimestral desde 2003: PNAD Contínua e, antes de 2012, PME emendada.

    Usa a mesma emenda da base do QPM (`qpm.dados.trabalho_capacidade`).

    Parameters
    ----------
    pnad : pandas.Series
        Desocupação da PNAD Contínua, %, mensal.

    Returns
    -------
    pandas.Series
        %, trimestral, dessazonalizada.
    """
    from qpm import dados as qd
    pme, _ = D.serie_sgs(10777, "01/01/2002")
    return qd.trabalho_capacidade({"desemp_pnad": pnad, "desemp_pme": pme})["UNR"].dropna()


def coleta():
    """Séries do satélite, com cópia local.

    Returns
    -------
    dict
        ``grupos`` (variação mensal, %), as séries de `SGS`, ``exp`` (Focus,
        %, mensal), ``u`` (desocupação trimestral, %) e ``fontes``.
    """
    g, f = {}, {}
    for k, c in pc.GRUPOS.items():
        g[k], f[f"IPCA {pc.ROTULOS[k].lower()}"] = D.serie_sgs(c, "01/01/2004")
    out = {"grupos": g}
    for k, c in SGS.items():
        out[k], f[k] = D.serie_sgs(c, "01/01/2002")
    out["exp"], f["Focus"] = pc.focus12()
    out["u"] = desocupacao_longa(out["desocupacao"])
    out["fontes"] = f
    return out


def trimestral(d):
    """Base trimestral da equação.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.

    Returns
    -------
    pandas.DataFrame
        ``serv`` (% a.a.) e as explicativas de `XS`; ``salario``, o rendimento
        nominal habitual em 4 trimestres (%), só para acompanhar.
    """
    from blocos.inflacao_grupos import trimestral as grupos
    q = grupos({"serv": d["grupos"]["serv"]})
    q["serv4"] = q["serv"].rolling(4).mean()
    q["exp"] = pc.media_trimestral(d["exp"])
    ig = 100 * ((1 + d["igpm"] / 100).rolling(12).apply(np.prod, raw=True) - 1)
    q["igpm12"] = ig.groupby(ig.index.to_period("Q")).last()
    q["hiato_u"] = (d["u"] - d["u"].rolling(20, min_periods=12).mean()).reindex(q.index)
    m = 100 * np.log(d["minimo"].groupby(d["minimo"].index.to_period("Q")).mean())
    q["minimo4"] = (m - m.shift(4)).reindex(q.index)
    p = (1 + d["ipca"] / 100).cumprod()
    w = 100 * np.log(pc.media_trimestral((d["rendimento"] * p).dropna()))
    q["salario"] = (w - w.shift(4)).reindex(q.index)
    return q


def phillips(q, o, h=pc.H):
    """Projeção da curva de Phillips dos serviços a partir de uma origem.

    As explicativas ficam no último valor; ``serv4`` acompanha a projeção.

    Parameters
    ----------
    q : pandas.DataFrame
        Saída de `trimestral`.
    o : pandas.Period
        Origem.
    h : int
        Horizonte.

    Returns
    -------
    previsao : numpy.ndarray
        % a.a.
    coef : dict
        Coeficientes.
    """
    hist = q.loc[:o].copy()
    prev, coef = [], {}
    for k in range(h):
        v, c = pc.prever_adl(hist, "serv", XS, hist.index[-1], h=1) if k == 0 else (None, None)
        if k == 0:
            coef = c
            if not c:
                return np.full(h, np.nan), {}
            v = float(v[0])
        else:
            u = hist.iloc[-1]
            v = coef["constante"] + coef["serv(-1)"] * u["serv"] + sum(
                coef[f"{x}({-l[0]})" if l[0] else x] * (u["serv4"] if x == "serv4" else ult[x]) for x, l in XS.items())
        if k == 0:
            ult = {x: float(hist[x].dropna().iloc[-1]) for x in XS}
        linha = {**{c_: np.nan for c_ in hist}, **ult, "serv": v}
        hist.loc[hist.index[-1] + 1] = linha
        hist.loc[hist.index[-1], "serv4"] = hist["serv"].iloc[-4:].mean()
        prev.append(float(v))
    return np.array(prev), coef


def combinar(a, b):
    """Média simples da curva de Phillips e do satélite de IPCA.

    Parameters
    ----------
    a, b : array_like or None
        Projeções, % a.a.; sem a segunda, fica a primeira.

    Returns
    -------
    numpy.ndarray
    """
    return np.asarray(a, float) if b is None else (np.asarray(a, float) + np.asarray(b, float)) / 2

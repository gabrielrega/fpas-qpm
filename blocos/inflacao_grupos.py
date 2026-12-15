"""IPCA por grupo coerente com o núcleo e o não-núcleo projetados pelo QPM.

O QPM projeta o núcleo (bens industriais + serviços) e o não-núcleo
(alimentação no domicílio + administrados), tri anualizados e
dessazonalizados. Dentro de cada bloco, a diferença entre os dois grupos
(serviços − industriais; administrados − alimentação no domicílio) segue um
AR(1) estimado de 2007 a 2025 (sem 2020–21), que parte da última diferença
observada e volta à média histórica. Com os pesos de `qpm.modelo.PESOS_GRUPOS`
(peso relativo ``w`` dentro do bloco), cada grupo é

``a = x − w_b·d`` e ``b = x + w_a·d``,

com ``x`` a taxa do bloco e ``d = b − a``; a média ponderada dos dois volta
exatamente à taxa do bloco. Livres = alimentação + industriais + serviços.

Bloco a jusante: não volta para a projeção
([ADR 0032](../../adr/0032-inflacao-por-grupo-e-demanda-e-oferta.md)).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from qpm import modelo as M

PARES = {"nucleo": ("ind", "serv"), "nao_nucleo": ("alim", "adm")}
"""Blocos do QPM e os dois grupos de cada um (``a``, ``b``); a diferença é ``b − a``."""
SGS_GRUPOS = {"alim": 27864, "ind": 27863, "serv": 10844, "adm": 4449}
"""Variação mensal dos grupos do IPCA no SGS, %."""
INICIO = "2007-01-01"
"""Início da amostra do AR(1) das diferenças."""
COVID = ("2020Q1", "2021Q4")
"""Trimestres fora da estimação."""


def trimestral(series: dict):
    """IPCA por grupo, tri anualizado e dessazonalizado.

    Parameters
    ----------
    series : dict of pandas.Series
        Variação mensal (%) de ``alim``, ``ind``, ``serv`` e ``adm``.

    Returns
    -------
    pandas.DataFrame
        Trimestral (índice ``Period``), % a.a., só trimestres completos;
        dessazonalização por `qpm.dados.dessazonalizar`.
    """
    from qpm.dados import dessazonalizar
    out = {}
    for g, s in series.items():
        sa = dessazonalizar(s.dropna())
        q = sa.index.to_period("Q")
        gr = (1 + sa / 100).groupby(q)
        tri = gr.prod()[gr.count() == 3]
        out[g] = (tri ** 4 - 1) * 100
    return pd.DataFrame(out).dropna()


def insumos(series: dict):
    """Diferenças entre grupos e AR(1) de cada uma.

    Parameters
    ----------
    series : dict of pandas.Series
        Variação mensal (%) dos quatro grupos (sem rede: os testes passam
        séries sintéticas). Use `baixar` para as séries do SGS.

    Returns
    -------
    dict
        ``ultimo`` (último trimestre completo), ``historico`` (últimos 8
        trimestres de cada grupo, % a.a.) e, por bloco, ``{media, rho,
        ultima}`` da diferença (p.p.).
    """
    q = trimestral(series)
    ok = q[(q.index < pd.Period(COVID[0], freq="Q")) | (q.index > pd.Period(COVID[1], freq="Q"))]
    ok = ok[ok.index >= pd.Period(INICIO, freq="Q")]
    out = {"ultimo": str(q.index[-1]),
           "historico": {"trimestres": [str(p) for p in q.index[-8:]], **{g: [round(float(v), 4) for v in q[g].iloc[-8:]] for g in q}}}
    for bloco, (a, b) in PARES.items():
        d = (ok[b] - ok[a])
        mu = float(d.mean())
        x, y = (d.shift(1) - mu).dropna(), (d - mu).iloc[1:]
        rho = float(np.dot(x, y.loc[x.index]) / np.dot(x, x))
        out[bloco] = {"media": round(mu, 4), "rho": round(min(max(rho, 0.0), 0.95), 4),
                      "ultima": round(float(q[b].iloc[-1] - q[a].iloc[-1]), 4)}
    return out


def baixar():
    """Variação mensal dos quatro grupos do IPCA (SGS, com cópia local).

    Returns
    -------
    dict of pandas.Series
        ``alim``, ``ind``, ``serv`` e ``adm``, variação mensal, %.
    """
    from fpas import dados as D
    return {g: D.serie_sgs(c, "01/01/2003")[0] for g, c in SGS_GRUPOS.items()}


def _pesos():
    w = M.PESOS_GRUPOS
    return {bloco: (w[a] / (w[a] + w[b]), w[b] / (w[a] + w[b])) for bloco, (a, b) in PARES.items()}


def projetar(ins: dict, trimestres_proj, proj):
    """IPCA por grupo nos trimestres projetados.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_proj : list of str
        Trimestres projetados pelo QPM.
    proj : dict of list
        ``DLA_CPIX`` (núcleo) e ``DLA_CPIN`` (não-núcleo), tri anualizados,
        % a.a., alinhados a `trimestres_proj`.

    Returns
    -------
    dict
        ``trimestral`` (``trimestres`` e, por grupo e para ``livres``, a taxa
        tri anualizada, % a.a., a partir do primeiro trimestre sem dado dos
        grupos) e ``anual`` (``{ano, alim, ind, serv, adm, livres}``: variação
        dezembro sobre dezembro, dessazonalizada, %, para anos completos com
        algum trimestre projetado).
    """
    w = _pesos()
    ult = pd.Period(ins["ultimo"], freq="Q")
    d = {b: ins[b]["ultima"] for b in PARES}
    tri, out = [], {g: [] for g in ["alim", "ind", "serv", "adm"]}
    for q, xn, xc in zip(trimestres_proj, proj["DLA_CPIX"], proj["DLA_CPIN"]):
        if pd.Period(q, freq="Q") <= ult:
            continue
        for bloco, x in (("nucleo", xn), ("nao_nucleo", xc)):
            p = ins[bloco]
            d[bloco] = p["media"] + p["rho"] * (d[bloco] - p["media"])
            a, b = PARES[bloco]
            wa, wb = w[bloco]
            out[a].append(round(float(x) - wb * d[bloco], 4))
            out[b].append(round(float(x) + wa * d[bloco], 4))
        tri.append(q)
    pw = M.PESOS_GRUPOS
    livres = [round((pw["alim"] * a + pw["ind"] * i + pw["serv"] * s) / (pw["alim"] + pw["ind"] + pw["serv"]), 4)
              for a, i, s in zip(out["alim"], out["ind"], out["serv"])]
    todos = {g: dict(zip(ins["historico"]["trimestres"], ins["historico"][g])) for g in out}
    for g in out:
        todos[g].update(zip(tri, out[g]))
    todos["livres"] = {q: (pw["alim"] * todos["alim"][q] + pw["ind"] * todos["ind"][q] + pw["serv"] * todos["serv"][q])
                       / (pw["alim"] + pw["ind"] + pw["serv"]) for q in todos["alim"]}
    anual = []
    for a in sorted({int(q[:4]) for q in tri}):
        qs = [f"{a}Q{k}" for k in range(1, 5)]
        if all(q in todos["alim"] for q in qs):
            anual.append({"ano": a, **{g: round(float((np.prod([(1 + todos[g][q] / 100) ** 0.25 for q in qs]) - 1) * 100), 2)
                                       for g in ["alim", "ind", "serv", "adm", "livres"]}})
    return {"trimestral": {"trimestres": tri, **out, "livres": livres}, "anual": anual}

"""Bloco a jusante de contas externas: balança comercial, transações
correntes, investimento direto e necessidade de financiamento externo em % do
PIB e em dólares, com o câmbio e o PIB nominal da projeção (ADR 0042).

Parte dos últimos quatro trimestres da última edição do satélite de contas
externas (`satelites.contas_externas`) e mantém a razão de cada fluxo ao PIB
em dólares do mesmo trimestre do ano anterior: as elasticidades a atividade,
câmbio e commodities pioraram a projeção fora da amostra e ficam só como
sensibilidade no satélite. Não volta para a projeção.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SATELITE = Path(__file__).resolve().parent.parent / "satelites" / "contas_externas" / "saida" / "ultima.json"
"""Última edição do satélite de contas externas."""

FLUXOS = ("exp", "imp", "serv", "renda1", "renda2", "idp")
"""Fluxos trimestrais do balanço de pagamentos (US$ milhões): exportações e
importações de bens, saldos de serviços, renda primária e renda secundária, e
investimento direto no país."""


def simular(coef, ini, dy, dfx, gnom, dp=None):
    r"""Fluxos trimestrais projetados.

    Exportações e importações em dólares crescem, contra o mesmo trimestre do
    ano anterior, por elasticidades:

    .. math::
        \Delta_4 x_t = a_x + b_x\,\Delta_4 p_t, \qquad
        \Delta_4 m_t = a_m + b_m\,\Delta_4 y_t + c_m\,\Delta_4 e_t,

    com :math:`p` o IC-Br em dólares, :math:`y` a atividade e :math:`e` o
    câmbio (variações logarítmicas × 100). Serviços, rendas e investimento
    direto repetem a razão ao PIB em dólares do mesmo trimestre do ano
    anterior. O PIB em dólares de 12 meses cresce pelo PIB nominal e se
    converte pelo câmbio médio de 4 trimestres.

    Parameters
    ----------
    coef : dict or None
        ``ax``, ``bx``, ``am``, ``bm`` e ``cm``. ``None``: exportações e
        importações também repetem a razão ao PIB em dólares (todas as
        razões paradas, a projeção central desde a 1.14.0).
    ini : dict
        Últimos 4 trimestres observados: listas ``exp``, ``imp``, ``serv``,
        ``renda1``, ``renda2``, ``idp`` (US$ milhões), ``icbr`` (IC-Br em
        dólares), ``fx`` (R$/US$, média do trimestre), ``pib_usd`` (PIB de 12
        meses em dólares, US$ milhões) e o escalar ``pib_brl`` (PIB em reais
        de 12 meses no último trimestre, R$ milhões).
    dy : array_like
        Crescimento da atividade contra o mesmo trimestre do ano anterior, %.
    dfx : array_like
        Câmbio médio projetado por trimestre, R$/US$.
    gnom : array_like
        Crescimento do PIB nominal em 4 trimestres, % (aplicado a 1/4 por
        trimestre).
    dp : array_like, optional
        IC-Br em dólares projetado; parado no último valor se ausente.

    Returns
    -------
    dict
        Listas trimestrais: os fluxos de `FLUXOS`, ``bc`` (balança de bens),
        ``tc`` (transações correntes), ``pib_usd`` (PIB de 12 meses, US$
        milhões), e ``tc_pib``, ``bc_pib``, ``idp_pib`` e ``nfe_pib`` (somas
        de 4 trimestres em % do PIB; NFE = −TC − IDP).
    """
    n = len(dy)
    h = {k: list(map(float, ini[k])) for k in FLUXOS}
    fx = list(map(float, ini["fx"]))
    ic = list(map(float, ini["icbr"]))
    dp = np.full(n, ic[-1]) if dp is None else np.asarray(dp, float)
    pib = float(ini["pib_brl"])
    pib_hist = list(map(float, ini["pib_usd"]))
    out = {k: [] for k in (*FLUXOS, "bc", "tc", "pib_usd", "tc_pib", "bc_pib", "idp_pib", "nfe_pib")}
    for t in range(n):
        ic.append(float(dp[t]))
        fx.append(float(dfx[t]))
        if coef is not None:
            dx = coef["ax"] + coef["bx"] * 100 * np.log(ic[-1] / ic[-5])
            dm = coef["am"] + coef["bm"] * float(dy[t]) + coef["cm"] * 100 * np.log(fx[-1] / fx[-5])
        pib *= (1 + float(gnom[t]) / 100) ** 0.25
        pib_usd = pib / np.mean(fx[-4:])
        pib_hist.append(pib_usd)
        escala = pib_usd / pib_hist[-5]
        if coef is None:
            h["exp"].append(h["exp"][-4] * escala)
            h["imp"].append(h["imp"][-4] * escala)
        else:
            h["exp"].append(h["exp"][-4] * np.exp(dx / 100))
            h["imp"].append(h["imp"][-4] * np.exp(dm / 100))
        for k in ("serv", "renda1", "renda2", "idp"):
            h[k].append(h[k][-4] * escala)
        bc = [x - m for x, m in zip(h["exp"][-4:], h["imp"][-4:])]
        tc = [b + s + r1 + r2 for b, s, r1, r2 in zip(bc, h["serv"][-4:], h["renda1"][-4:], h["renda2"][-4:])]
        for k in FLUXOS:
            out[k].append(round(h[k][-1], 1))
        out["bc"].append(round(bc[-1], 1))
        out["tc"].append(round(tc[-1], 1))
        out["pib_usd"].append(round(pib_usd, 0))
        out["tc_pib"].append(round(100 * sum(tc) / pib_usd, 3))
        out["bc_pib"].append(round(100 * sum(bc) / pib_usd, 3))
        out["idp_pib"].append(round(100 * sum(h["idp"][-4:]) / pib_usd, 3))
        out["nfe_pib"].append(round(-out["tc_pib"][-1] - out["idp_pib"][-1], 3))
    return out


def insumos(caminho=SATELITE):
    """Elasticidades e ponto de partida da última edição do satélite.

    Parameters
    ----------
    caminho : pathlib.Path, default `SATELITE`
        Arquivo da edição.

    Returns
    -------
    dict or None
        ``edicao``, ``ultimo`` (último trimestre observado), ``coef`` e
        ``ini`` (ver `simular`); ``None`` sem edição.
    """
    p = Path(caminho)
    if not p.exists():
        return None
    ed = json.loads(p.read_text())
    d = ed.get("dados") or {}
    if "coef" not in d or "ini" not in d:
        return None
    return {"edicao": ed.get("edicao"), "ultimo": d["ultimo"], "coef": d["coef"], "ini": d["ini"]}


def projetar(ins, trimestres_proj, proj):
    """Contas externas no fim de cada ano da projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_proj : list of str
        Trimestres da projeção.
    proj : dict of list
        Séries exibidas da projeção: ``D4L_GDP`` (PIB em 4 trimestres, %),
        ``D4L_CPI`` (IPCA em 12 meses, %) e ``S`` (câmbio, R$/US$).

    Returns
    -------
    dict
        ``anual``: para cada 4º trimestre, ``bc``, ``tc``, ``idp`` e ``nfe`` em
        % do PIB (somas de 4 trimestres, razões paradas) e ``tc_usd`` (US$
        bilhões, pelo PIB em dólares do câmbio e do PIB nominal da projeção);
        ``{}`` sem insumos ou sem as séries.
    """
    if not ins or any(v not in proj for v in ("D4L_GDP", "D4L_CPI", "S")):
        return {}
    ult = ins["ultimo"]
    pos = [k for k, q in enumerate(trimestres_proj) if q > ult]
    if not pos:
        return {}
    k0 = pos[0]
    dy = proj["D4L_GDP"][k0:]
    fx = proj["S"][k0:]
    gn = [((1 + a / 100) * (1 + b / 100) - 1) * 100 for a, b in zip(proj["D4L_GDP"][k0:], proj["D4L_CPI"][k0:])]
    s = simular(None, ins["ini"], dy, fx, gn)
    tri = trimestres_proj[k0:]
    anual = []
    for k, q in enumerate(tri):
        if q.endswith("Q4"):
            anual.append({"ano": int(q[:4]), "bc": round(s["bc_pib"][k], 2), "tc": round(s["tc_pib"][k], 2),
                          "idp": round(s["idp_pib"][k], 2), "nfe": round(s["nfe_pib"][k], 2),
                          "tc_usd": round(s["tc_pib"][k] * s["pib_usd"][k] / 100 / 1000, 1)})
    return {"anual": anual}

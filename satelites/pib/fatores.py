r"""Modelo de fatores do nowcast do PIB (ADR 0070).

Fator dinâmico mensal único, com dinâmica AR(2) e idiossincráticos AR(1), de
frequência mista: a variação mensal (100·Δlog) de IBC-Br, PIM e PMC e a
variação trimestral do PIB, agregada pela regra de Mariano e Murasawa:

.. math:: \Delta y^Q_t = \tfrac13 u_t + \tfrac23 u_{t-1} + u_{t-2} + \tfrac23 u_{t-3} + \tfrac13 u_{t-4}

Estimação por máxima verossimilhança (algoritmo EM). O filtro de Kalman trata
os meses que faltam: não precisa completar os indicadores por AR. Março a
dezembro de 2020 ficam como dados ausentes.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from fpas import avaliacao as fav

NOME = "Fatores"
"""Nome do modelo nas tabelas."""

ITERACOES = 60
"""Máximo de iterações do EM."""

AUSENTES = ("2020-03", "2020-12")
"""Meses de 2020 tratados como ausentes."""


def painel(mensais, pib, alvo, ate=None):
    """Dados do modelo para um trimestre-alvo.

    Parameters
    ----------
    mensais : dict of pandas.Series
        Índices mensais dessazonalizados.
    pib : pandas.Series
        PIB dessazonalizado, índice trimestral.
    alvo : pandas.Period
        Trimestre a prever; o PIB entra até o anterior.
    ate : pandas.Period, optional
        Último mês conhecido dos indicadores (padrão, o que houver).

    Returns
    -------
    x : pandas.DataFrame
        Mensal, 100·Δlog, até o fim do trimestre-alvo.
    q : pandas.DataFrame
        Trimestral, coluna ``pib``, variação %, com o alvo ausente.
    """
    d = {}
    for k, s in mensais.items():
        s = s.copy()
        s.index = pd.DatetimeIndex(s.index).to_period("M")
        d[k] = 100 * np.log(s.loc[:ate] if ate is not None else s).diff()
    x = pd.DataFrame(d)
    x = x.reindex(pd.period_range(x.index[1], alvo.asfreq("M", "end"), freq="M"))
    x[(x.index >= pd.Period(AUSENTES[0], freq="M")) & (x.index <= pd.Period(AUSENTES[1], freq="M"))] = np.nan
    y = pib.copy()
    y.index = pd.DatetimeIndex(y.index).to_period("Q")
    y = (100 * (y / y.shift(1) - 1)).dropna().loc[:alvo - 1]
    y[y.index.year == int(AUSENTES[0][:4])] = np.nan
    return x, y.reindex(pd.period_range(y.index[0], alvo, freq="Q")).to_frame("pib")


def prever(x, q, params=None):
    """Nowcast do último trimestre do painel.

    Parameters
    ----------
    x, q : pandas.DataFrame
        Saída de `painel`.
    params : array_like, optional
        Parâmetros já estimados.

    Returns
    -------
    previsao : float
        Variação do PIB, %.
    params : numpy.ndarray
        Parâmetros usados.
    """
    from statsmodels.tsa.statespace.dynamic_factor_mq import DynamicFactorMQ
    m = DynamicFactorMQ(x, endog_quarterly=q, factors=1, factor_orders=2, idiosyncratic_ar1=True)
    m.ssm.filter_univariate = True      # o filtro multivariado perde precisão, e o EM para em pontos diferentes a cada máquina
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if params is None:
            params = np.asarray(m.fit(disp=False, maxiter=ITERACOES).params)
        r = m.smooth(params)
        p = r.get_prediction(end=len(x) - 1, information_set="smoothed").predicted_mean["pib"].iloc[-1]
    return float(p), params


def pseudo_oos(mensais, pib, trimestres):
    """Previsões fora da amostra por meses de informação, reestimadas uma vez por ano.

    Parameters
    ----------
    mensais, pib
        Como em `painel`.
    trimestres : iterable of pandas.Period
        Trimestres avaliados, em ordem.

    Returns
    -------
    dict
        ``(trimestre, m) → previsão, %``, com m de 1 a 3.
    """
    out, par = {}, {}
    for t in trimestres:
        for m in (1, 2, 3):
            x, q = painel(mensais, pib, t, t.asfreq("M", "start") + m - 1)
            out[(t, m)], par[t.year] = prever(x, q, par.get(t.year))
    return out


def _per(rotulo):
    return pd.Period(str(rotulo).replace("T", "Q"), freq="Q")


def incluir(R, oos, mensais, pib):
    """Acrescenta o modelo de fatores aos resultados das bridge equations.

    O modelo concorre à preferência pela mesma regra: o menor RMSE ex-COVID no
    conjunto de informação atual.

    Parameters
    ----------
    R : dict
        ``resultados.json`` da pipeline (`satelites.pib.pib_modelo.main`).
    oos : pandas.DataFrame
        CSV longo da pipeline.
    mensais : dict of pandas.Series
        Índices mensais dessazonalizados (IBC-Br, PIM e PMC).
    pib : pandas.Series
        PIB dessazonalizado, índice trimestral.

    Returns
    -------
    R : dict
        Com o modelo em ``nowcast``, ``metricas_oos`` e
        ``diebold_mariano_vs_AR1``, ``modelo_preferido`` e
        ``nowcast_yoy_sa`` refeitos e ``fatores_vs_bridges`` (p de
        Diebold-Mariano por m e modelo).
    oos : pandas.DataFrame
        Com as previsões do modelo.
    """
    R = {**R, "nowcast": dict(R["nowcast"]), "metricas_oos": dict(R["metricas_oos"]),
         "diebold_mariano_vs_AR1": dict(R["diebold_mariano_vs_AR1"])}
    base = oos[(oos["tipo"] == "pseudo_oos") & (oos["modelo"] == "AR(1)")]
    prev = pseudo_oos(mensais, pib, sorted({_per(t) for t in base["trimestre"]}))
    novo = base.assign(modelo=NOME, pib_qoq_pred=[prev[(_per(t), m)] for t, m in zip(base["trimestre"], base["meses_info"])])
    novo["erro"] = novo["pib_qoq_obs"] - novo["pib_qoq_pred"]
    oos = pd.concat([oos, novo], ignore_index=True)
    comp = {}
    for m in (1, 2, 3):
        g = oos[(oos["tipo"] == "pseudo_oos") & (oos["meses_info"] == m) & (oos["periodo"] != "COVID")]
        e = g.pivot_table(index="trimestre", columns="modelo", values="erro").dropna()
        z = e[NOME]
        R["metricas_oos"][f"{NOME}|m={m}"] = {"ex-COVID": {"RMSE": round(float(np.sqrt((z ** 2).mean())), 3), "MAE": round(float(z.abs().mean()), 3),
                                                          "bias": round(float(z.mean()), 3), "n": len(z)}}
        dm = {k: fav.diebold_mariano(z.to_numpy(), e[k].to_numpy(), 1) for k in e if k != NOME}
        R["diebold_mariano_vs_AR1"][f"{NOME}|m={m}"] = {"ex-COVID": dm["AR(1)"]}
        comp[str(m)] = {k: v["p"] for k, v in dm.items() if v and k != "AR(1)"}
    R["fatores_vs_bridges"] = comp
    m = max(R["m_atual"], 1)
    alvo = _per(R["alvo"])
    v, _ = prever(*painel(mensais, pib, alvo))
    s = R["metricas_oos"][f"{NOME}|m={m}"]["ex-COVID"]["RMSE"]
    R["nowcast"][NOME] = {"pib_qoq": round(v, 2), "ic90_lo": round(v - 1.645 * s, 2), "ic90_hi": round(v + 1.645 * s, 2), "rmse_oos_exCOVID": s}
    pref = min(R["nowcast"], key=lambda k: R["metricas_oos"][f"{k}|m={m}"]["ex-COVID"]["RMSE"])
    R["modelo_preferido"] = pref
    y = pib.copy()
    y.index = pd.DatetimeIndex(y.index).to_period("Q")
    R["nowcast_yoy_sa"] = round(float((y[alvo - 1] * (1 + R["nowcast"][pref]["pib_qoq"] / 100) / y[alvo - 4] - 1) * 100), 2)
    return R, oos

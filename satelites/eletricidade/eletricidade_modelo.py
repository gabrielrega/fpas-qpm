"""Modelo do satélite de eletricidade e hidrologia.

* **Reservatórios:** energia armazenada (EAR) do Sistema Interligado
  Nacional, soma dos subsistemas do ONS, % da capacidade, diária; posição
  contra o mesmo dia dos anos anteriores.
* **Energia elétrica no IPCA:** regressão mensal da variação do item energia
  elétrica residencial (SIDRA 1419 e 7060) em dummies de mês (reajustes
  sazonais) e na variação da EAR no mês anterior (bandeiras tarifárias).
  Projeção de 3 meses com a EAR seguindo a variação média de cada mês.
"""
from __future__ import annotations

import io
from datetime import date

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados

URL_EAR = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/ear_subsistema_di/EAR_DIARIO_SUBSISTEMA_{ano}.csv"
"""EAR diária por subsistema (ONS, dados abertos)."""

ITEM = 7485
"""Energia elétrica residencial no IPCA (classificação 315)."""

INICIO_OOS = "2016-01"
"""Primeiro mês da avaliação fora da amostra."""


def _ear(anos):
    fr = []
    for a in anos:
        try:
            fr.append(pd.read_csv(io.BytesIO(fdados.baixar(URL_EAR.format(ano=a), timeout=120)), sep=";"))
        except RuntimeError:
            if a < date.today().year:
                raise
    e = pd.concat(fr)
    e["data"] = pd.to_datetime(e["ear_data"].astype(str).str.slice(0, 10))
    g = e.groupby("data")[["ear_verif_subsistema_mwmes", "ear_max_subsistema"]].sum()
    return (100 * g.iloc[:, 0] / g.iloc[:, 1]).rename("valor")


def coleta(hoje=None):
    """EAR do SIN e energia elétrica no IPCA, com cópia local.

    Parameters
    ----------
    hoje : datetime.date, optional
        Data de referência.

    Returns
    -------
    dict
        ``ear`` (diária, %), ``energia`` (variação mensal no IPCA, %),
        ``peso`` (peso no IPCA, %, último) e ``fontes``.
    """
    hoje = hoje or date.today()
    fontes = {}
    ear, fontes["EAR"] = fdados.com_copia("ons_ear_sin", lambda: _ear(range(2002, hoje.year + 1)), "ONS, EAR diária por subsistema")
    ser = {}
    for v in (63, 66):
        fr = []
        for t in (1419, 7060):
            x, fontes[f"IPCA {t} v{v}"] = fdados.tabela_sidra(f"ipca_energia_{t}_{v}", t, v, 315, [ITEM])
            fr.append(x)
        x = pd.concat(fr)
        ser[v] = pd.Series(x["valor"].values, index=pd.PeriodIndex([f"{str(s)[:4]}-{str(s)[4:6]}" for s in x["periodo"]], freq="M")).sort_index()
    ear.index = pd.DatetimeIndex(ear.index)
    return {"ear": ear, "energia": ser[63], "peso": float(ser[66].dropna().iloc[-1]), "fontes": fontes}


def painel(ear, energia):
    """Painel mensal: variação da energia no IPCA, EAR no fim do mês e a variação dela.

    Parameters
    ----------
    ear : pandas.Series
        EAR diária (%).
    energia : pandas.Series
        Variação mensal da energia elétrica no IPCA (%).

    Returns
    -------
    pandas.DataFrame
        ``y``, ``ear`` (fim do mês), ``dear1`` (variação da EAR no mês
        anterior, p.p.) e ``mes``.
    """
    em = ear.groupby(ear.index.to_period("M")).last()
    idx = em.index.union(energia.index)
    em = em.reindex(idx)
    d = pd.DataFrame({"y": energia.reindex(idx), "ear": em, "dear1": em.diff().shift(1)})
    d["mes"] = d.index.month
    return d


def _ajustar(d, ate):
    tr = d[(d.index < ate)].dropna(subset=["y", "dear1"])
    X = pd.concat([pd.get_dummies(tr["mes"], prefix="m").astype(float), tr[["dear1"]]], axis=1)
    return sm.OLS(tr["y"], X).fit()


def _prever(r, mes, dear1):
    return float(r.params.get(f"m_{mes}", 0.0) + r.params["dear1"] * dear1)


def avaliar(d):
    """Erro de 1 mês contra a média do mesmo mês, desde `INICIO_OOS`.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel`.

    Returns
    -------
    list
        RMSE do modelo, RMSE da média do mês, p de Diebold-Mariano e meses (p.p.).
    """
    from fpas import avaliacao as fav

    E, R = [], []
    for t in d.dropna(subset=["y", "dear1"]).index:
        if t < pd.Period(INICIO_OOS, freq="M"):
            continue
        r = _ajustar(d, t)
        E.append(_prever(r, t.month, d.loc[t, "dear1"]) - d.loc[t, "y"])
        R.append(float(d[(d.index < t) & (d["mes"] == t.month)]["y"].mean()) - d.loc[t, "y"])
    dm = fav.diebold_mariano(E, R)
    return [fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"], len(E)]


def projetar(d, n=3):
    """Energia elétrica no IPCA nos `n` meses depois do último divulgado.

    A EAR segue a variação média histórica de cada mês a partir do último
    fim de mês observado.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel`.
    n : int, default 3
        Meses.

    Returns
    -------
    dict
        ``meses``, ``var`` (%), ``dear1`` (p.p.) e ``dp`` (desvio do resíduo).
    """
    ult = d["y"].dropna().index.max()
    r = _ajustar(d, ult + 1)
    em = d["ear"].copy()
    med = d["ear"].diff().groupby(d["mes"]).mean()
    meses, var, dears = [], [], []
    for k in range(1, n + 1):
        t = ult + k
        prev = t - 1
        if not np.isfinite(em.get(prev, np.nan)):
            em[prev] = em[prev - 1] + med[prev.month]
        if not np.isfinite(em.get(prev - 1, np.nan)):
            em[prev - 1] = em[prev - 2] + med[(prev - 1).month]
        da = float(em[prev] - em[prev - 1])
        meses.append(str(t)); var.append(_prever(r, t.month, da)); dears.append(da)
    return {"meses": meses, "var": var, "dear1": dears, "dp": float(np.sqrt(r.mse_resid)), "coef": float(r.params["dear1"])}


def posicao(ear, anos=10):
    """EAR do último dia contra o mesmo dia do ano nos anos anteriores.

    Parameters
    ----------
    ear : pandas.Series
        EAR diária (%).
    anos : int, default 10
        Anos de comparação.

    Returns
    -------
    dict
        ``data``, ``ear``, ``media``, ``minimo``, ``maximo`` (%) e ``percentil`` (0 a 100).
    """
    d = ear.index.max()
    v = float(ear.iloc[-1])
    ant = [ear.get(d - pd.DateOffset(years=k)) for k in range(1, anos + 1)]
    ant = np.array([x for x in ant if x is not None and np.isfinite(x)], float)
    return {"data": f"{d:%Y-%m-%d}", "ear": v, "media": float(ant.mean()), "minimo": float(ant.min()), "maximo": float(ant.max()),
            "percentil": float(100 * (ant < v).mean())}

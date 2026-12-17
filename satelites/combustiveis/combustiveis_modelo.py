"""Modelo do satélite de combustíveis: do Brent em reais ao IPCA.

Para gasolina, óleo diesel e gás de botijão (itens do IPCA), regressão mensal
da variação do item na variação do Brent em reais (100·Δlog de Brent × PTAX)
no mês e nos três anteriores, estimada no regime de preços atual da Petrobras
(desde maio de 2023). A projeção usa o Brent observado e, adiante, o STEO da
EIA (`satelites.petroleo.petroleo_modelo`), com o câmbio parado na última
PTAX. A contribuição ao IPCA é o peso do item vezes a variação.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados

ITENS = {"gasolina": 7657, "diesel": 7659, "glp": 7482}
"""Itens do IPCA (classificação 315 das tabelas 1419 e 7060)."""

ROTULOS = {"gasolina": "Gasolina", "diesel": "Óleo diesel", "glp": "Gás de botijão"}

INICIO_REGIME = "2023-05"
"""Início do regime de preços atual da Petrobras."""

INICIO_OOS = "2017-10"
"""Primeiro mês da avaliação fora da amostra."""

DEFASAGENS = 4
"""Meses do Brent na regressão (o corrente e os três anteriores)."""


def coleta():
    """IPCA dos itens, Brent diário, PTAX e STEO, com cópia local.

    Returns
    -------
    dict
        ``var`` e ``peso`` (DataFrame mensal por item, % ao mês e % do IPCA),
        ``brent`` (diário, US$/barril), ``ptax`` (diária, R$/US$), ``steo``
        (mensal, US$/barril), ``steo_data`` e ``fontes``.
    """
    from qpm import dados as qd
    from satelites.petroleo import petroleo_modelo as pm

    fontes = {}
    tabs = {}
    for v, nome in ((63, "var"), (66, "peso")):
        fr = []
        for t in (1419, 7060):
            x, fontes[f"IPCA {t} v{v}"] = fdados.tabela_sidra(f"ipca_combustiveis_{t}_{v}", t, v, 315, list(ITENS.values()))
            fr.append(x)
        x = pd.concat(fr)
        x["item"] = x["categoria"].astype(int).map({c: k for k, c in ITENS.items()})
        p = x.pivot_table(index="periodo", columns="item", values="valor")
        p.index = pd.PeriodIndex([f"{str(s)[:4]}-{str(s)[4:6]}" for s in p.index], freq="M")
        tabs[nome] = p.sort_index()
    br, fontes["Brent"] = qd.brent_diario(com_fonte=True)
    px, fontes["PTAX"] = fdados.serie_sgs(1, "01/01/2007")
    st, data, fontes["STEO"] = pm.steo()
    return {"var": tabs["var"], "peso": tabs["peso"], "brent": br, "ptax": pd.Series(px.values, index=pd.DatetimeIndex(px.index)),
            "steo": st, "steo_data": data, "fontes": fontes}


def petroleo_reais(brent, ptax, steo, ate):
    """Brent em reais, mensal, com o STEO e o câmbio parado depois do observado.

    Parameters
    ----------
    brent, ptax : pandas.Series
        Diárias.
    steo : pandas.Series
        Mensal (US$/barril).
    ate : pandas.Period
        Último mês.

    Returns
    -------
    tuple of pandas.Series
        Variação mensal (100·Δlog, %) e marcação ``True`` nos meses
        observados por completo.
    """
    bm = brent.groupby(brent.index.to_period("M")).mean()
    pm_ = ptax.groupby(ptax.index.to_period("M")).mean()
    ult = brent.index.max()
    meses = pd.period_range(bm.index.min(), ate, freq="M")
    usd, obs = [], []
    for m in meses:
        completo = m.end_time.normalize() <= ult.normalize() + pd.Timedelta(days=3) and m in bm.index
        usd.append(float(bm[m]) if completo else float(steo.get(m, bm.iloc[-1])))
        obs.append(bool(completo))
    usd = pd.Series(usd, index=meses)
    fx = pm_.reindex(meses).ffill().fillna(float(ptax.iloc[-1]))
    fx[~pd.Series(obs, index=meses)] = float(ptax.iloc[-1])
    return (100 * np.log(usd * fx)).diff(), pd.Series(obs, index=meses)


def _X(oil, idx):
    return pd.DataFrame({f"o{k}": oil.shift(k) for k in range(DEFASAGENS)}).reindex(idx)


def ajustar(var, oil, item, ini=INICIO_REGIME, ate=None):
    """Regressão do item no Brent em reais.

    Parameters
    ----------
    var : pandas.DataFrame
        Variação mensal dos itens (%).
    oil : pandas.Series
        Variação mensal do Brent em reais (%).
    item : str
        Chave de `ITENS`.
    ini : str
        Primeiro mês.
    ate : pandas.Period, optional
        Último mês.

    Returns
    -------
    statsmodels results
    """
    y = var[item].loc[ini:ate].dropna()
    d = pd.concat([y.rename("y"), _X(oil, y.index)], axis=1).dropna()
    return sm.OLS(d["y"], sm.add_constant(d.drop(columns="y"))).fit()


def projetar(var, peso, oil, fim):
    """Variação e contribuição ao IPCA de cada item nos meses depois do último IPCA.

    Parameters
    ----------
    var, peso : pandas.DataFrame
        Variação (%) e peso (% do IPCA) mensais dos itens.
    oil : pandas.Series
        Saída de `petroleo_reais` (até `fim`).
    fim : pandas.Period
        Último mês projetado.

    Returns
    -------
    dict
        ``meses``; por item: ``var`` (% ao mês), ``contrib`` (p.p. do IPCA),
        ``repasse`` (soma dos coeficientes) e ``dp`` (desvio do resíduo).
    """
    ult = var.dropna(how="all").index.max()
    meses = pd.period_range(ult + 1, fim, freq="M")
    out = {"meses": [str(m) for m in meses]}
    for k in ITENS:
        r = ajustar(var, oil, k)
        X = sm.add_constant(_X(oil, meses), has_constant="add")
        v = X @ r.params
        w = float(peso[k].dropna().iloc[-1])
        out[k] = {"var": v.tolist(), "contrib": (w / 100 * v).tolist(), "repasse": float(r.params.drop("const").sum()),
                  "dp": float(np.sqrt(r.mse_resid)), "peso": w}
    return out


def acumulado(var_hist, proj, item, ano):
    """Variação do item no ano (dezembro sobre dezembro), com o realizado e a projeção.

    Parameters
    ----------
    var_hist : pandas.DataFrame
        Variação mensal realizada.
    proj : dict
        Saída de `projetar`.
    item : str
        Chave de `ITENS`.
    ano : int
        Ano.

    Returns
    -------
    float or None
        %; ``None`` se faltar algum mês.
    """
    s = var_hist[item].dropna().copy()
    for m, v in zip(proj["meses"], proj[item]["var"]):
        s[pd.Period(m, freq="M")] = v
    a = s[s.index.year == ano]
    return float((np.prod(1 + a / 100) - 1) * 100) if len(a) == 12 else None


def avaliar(var, oil):
    """Erro de 1 mês com o Brent conhecido, contra a média, desde `INICIO_OOS`.

    A regressão usa os meses desde outubro de 2016 (paridade de importação e
    regime atual) até o mês anterior; a referência é a média do mesmo período.

    Parameters
    ----------
    var : pandas.DataFrame
        Variação mensal dos itens (%).
    oil : pandas.Series
        Variação mensal do Brent em reais (%), observada.

    Returns
    -------
    list of list
        Por item: rótulo, RMSE do modelo, RMSE da média, p de Diebold-Mariano, meses (p.p.).
    """
    from fpas import avaliacao as fav

    lin = []
    for k in ITENS:
        E, R = [], []
        for t in var[k].loc[INICIO_OOS:].dropna().index:
            r = ajustar(var, oil, k, "2016-10", t - 1)
            x = _X(oil, pd.PeriodIndex([t], freq="M"))
            if x.isna().any().any():
                continue
            p = float(r.params["const"] + (r.params.drop("const") * x.iloc[0]).sum())
            mu = float(var[k].loc["2016-10":t - 1].mean())
            E.append(p - var[k][t])
            R.append(mu - var[k][t])
        dm = fav.diebold_mariano(E, R)
        lin.append([ROTULOS[k], fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"], len(E)])
    return lin

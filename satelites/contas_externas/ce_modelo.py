"""Contas do satélite de contas externas: base trimestral do balanço de
pagamentos, estimação das elasticidades de exportações e importações e
avaliação fora da amostra. A projeção usa `blocos.contas_externas.simular`,
a mesma conta do bloco a jusante.

Fluxos em US$ milhões por trimestre (soma dos meses); variações em 4
trimestres em log × 100.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from blocos import contas_externas as bce
from fpas import dados as fdados

SERIES = {
    "exp": 22708,      # exportações de bens, US$ milhões no mês (BPM6)
    "imp": 22709,      # importações de bens, US$ milhões no mês
    "serv": 22719,     # serviços, saldo, US$ milhões no mês
    "renda1": 22800,   # renda primária, saldo, US$ milhões no mês
    "renda2": 22838,   # renda secundária, saldo, US$ milhões no mês
    "tc": 22701,       # transações correntes, saldo, US$ milhões no mês
    "idp": 22885,      # investimento direto no país, US$ milhões no mês
    "pib_brl": 4382,   # PIB acumulado em 12 meses, R$ milhões
    "icbr_usd": 29042,  # IC-Br em dólares, índice
    "ibc": 24364,      # IBC-Br dessazonalizado, índice
    "ptax": 3698,      # dólar PTAX, venda, média do mês, R$/US$
    "ipca": 433,       # IPCA, variação mensal, %
}
"""Séries do SGS usadas pelo satélite (código e conceito)."""

INICIO = "2004Q1"
"""Início da amostra das elasticidades."""

EXCLUIR = ("2020Q1", "2021Q4")
"""Trimestres fora da estimação e dos alvos da avaliação (pandemia)."""


def coleta():
    """Baixa as séries do SGS e as medianas anuais do Focus.

    Returns
    -------
    dict
        ``series`` (pandas.Series mensais), ``focus`` (medianas anuais de PIB,
        IPCA, câmbio de fim de ano, conta corrente e investimento direto, em
        US$ bilhões, última coleta) e ``fontes``.
    """
    series, fontes = {}, {}
    for nome, cod in SERIES.items():
        series[nome], fontes[nome] = fdados.serie_sgs(cod)
    try:
        f = fdados.olinda("ExpectativasMercadoAnuais",
                          "(Indicador eq 'PIB Total' or Indicador eq 'IPCA' or Indicador eq 'Câmbio' or Indicador eq 'Conta corrente' "
                          "or Indicador eq 'Investimento direto no país' or Indicador eq 'Balança comercial') and baseCalculo eq 0 and Data ge '"
                          + (pd.Timestamp.today() - pd.Timedelta(days=30)).strftime("%Y-%m-%d") + "'",
                          "Indicador,IndicadorDetalhe,Data,DataReferencia,Mediana")
        f = f[f["Data"] == f["Data"].max()].copy()
        f["DataReferencia"] = f["DataReferencia"].astype(int)
        fontes["focus"] = "BCB Focus (Olinda), " + str(f["Data"].max())
    except Exception as e:  # noqa: BLE001
        f = pd.DataFrame(columns=["Indicador", "IndicadorDetalhe", "Data", "DataReferencia", "Mediana"])
        fontes["focus"] = f"BCB Focus indisponível ({e})"
    return {"series": series, "focus": f, "fontes": fontes}


def trimestral(series):
    """Base trimestral (só trimestres completos).

    Parameters
    ----------
    series : dict of pandas.Series
        Séries mensais de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Fluxos somados no trimestre (US$ milhões), ``pib_brl`` (R$ milhões, 12
        meses, último mês), ``icbr``, ``ibc`` e ``fx`` (médias), e as
        variações em 4 trimestres ``dx``, ``dm``, ``dp``, ``dy`` e ``dfx``
        (log × 100).
    """
    def q(nome, how):
        s = series[nome].copy()
        s.index = pd.DatetimeIndex(s.index).to_period("M")
        g = s.groupby(s.index.asfreq("Q"))
        v = getattr(g, how)()
        return v.where(g.count() == 3)

    b = pd.DataFrame({k: q(k, "sum") for k in ("exp", "imp", "serv", "renda1", "renda2", "tc", "idp")})
    b["pib_brl"] = q("pib_brl", "last")
    b["icbr"] = q("icbr_usd", "mean")
    b["ibc"] = q("ibc", "mean")
    b["fx"] = q("ptax", "mean")
    ip = series["ipca"].copy()
    ip.index = pd.DatetimeIndex(ip.index).to_period("M")
    lq = np.log1p(ip / 100).groupby(ip.index.asfreq("Q")).agg(["sum", "count"])
    b["pi4"] = (np.expm1(lq["sum"].rolling(4).sum()) * 100).where(lq["count"] == 3)
    for k, c in (("dx", "exp"), ("dm", "imp"), ("dp", "icbr"), ("dy", "ibc"), ("dfx", "fx")):
        b[k] = 100 * np.log(b[c] / b[c].shift(4))
    b["dpib"] = 100 * np.log(b["pib_brl"] / b["pib_brl"].shift(4))
    return b.sort_index()


def _sem_pandemia(idx):
    return (idx < pd.Period(EXCLUIR[0], "Q")) | (idx > pd.Period(EXCLUIR[1], "Q"))


def estimar(b, ate=None):
    """Elasticidades de exportações e importações.

    MQO das variações em 4 trimestres, sem 2020–21: exportações no IC-Br em
    dólares; importações na atividade (IBC-Br) e no câmbio.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    ate : pandas.Period, optional
        Último trimestre usado.

    Returns
    -------
    dict
        ``ax``, ``bx``, ``am``, ``bm`` e ``cm`` (ver
        `blocos.contas_externas.simular`), mais ``r2x`` e ``r2m``.
    """
    x = b.loc[pd.Period(INICIO, "Q"):]
    if ate is not None:
        x = x.loc[:ate]
    x = x[_sem_pandemia(x.index)]
    ex = x[["dx", "dp"]].dropna()
    Xx = np.column_stack([np.ones(len(ex)), ex["dp"]])
    px, *_ = np.linalg.lstsq(Xx, ex["dx"].values, rcond=None)
    im = x[["dm", "dy", "dfx"]].dropna()
    Xm = np.column_stack([np.ones(len(im)), im["dy"], im["dfx"]])
    pm, *_ = np.linalg.lstsq(Xm, im["dm"].values, rcond=None)
    r2 = lambda y, X, p: float(1 - np.var(y - X @ p) / np.var(y))  # noqa: E731
    return {"ax": float(px[0]), "bx": float(px[1]), "am": float(pm[0]), "bm": float(pm[1]), "cm": float(pm[2]),
            "r2x": r2(ex["dx"].values, Xx, px), "r2m": r2(im["dm"].values, Xm, pm)}


def ponto_de_partida(b, ate=None):
    """Últimos 4 trimestres observados, no formato de `blocos.contas_externas.simular`.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    ate : pandas.Period, optional
        Último trimestre; o último com transações correntes se ausente.

    Returns
    -------
    dict
        Listas de 4 valores por fluxo, ``icbr``, ``fx`` e ``pib_usd``, e
        ``pib_brl``.
    """
    o = ate or b["tc"].dropna().index[-1]
    u = b.loc[o - 3:o]
    ini = {k: [round(float(v), 1) for v in u[k]] for k in (*bce.FLUXOS, "icbr", "fx")}
    ini["fx"] = [round(float(v), 4) for v in u["fx"]]
    ini["pib_brl"] = float(b.loc[o, "pib_brl"])
    ini["pib_usd"] = [round(float(v), 0) for v in (b["pib_brl"] / b["fx"].rolling(4).mean()).loc[o - 3:o]]
    return ini


def tc_pib(b):
    """Transações correntes em 4 trimestres, % do PIB em dólares.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.

    Returns
    -------
    pandas.Series
        % do PIB, por trimestre.
    """
    pib_usd = b["pib_brl"] / b["fx"].rolling(4).mean()
    return 100 * b["tc"].rolling(4).sum() / pib_usd


def avaliar(b, horizontes=(4, 8), inicio="2012Q1"):
    """Transações correntes em % do PIB fora da amostra.

    Em cada origem, projeta com a atividade, o câmbio, o IC-Br e o PIB
    nominal realizados (avaliação condicional às premissas, como o satélite é
    usado) de dois jeitos: razões ao PIB paradas (projeção central) e
    elasticidades de exportações e importações reestimadas até a origem.
    Compara com o passeio aleatório da razão. Sem alvos em 2020–21.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    horizontes : tuple of int
        Horizontes, em trimestres.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        Por horizonte: ``razoes``, ``elasticidades`` e ``passeio`` (RMSE, p.p.
        do PIB) e ``n``.
    """
    alvo = tc_pib(b)
    out = {}
    for h in horizontes:
        er, ee, ep = [], [], []
        for o in b.index[b.index >= pd.Period(inicio, "Q")]:
            fim = o + h
            if fim not in alvo.index or np.isnan(alvo.get(fim, np.nan)) or not _sem_pandemia(pd.PeriodIndex([fim]))[0]:
                continue
            fut = b.loc[o + 1:fim]
            if fut[["dy", "fx", "icbr", "dpib"]].isna().any().any() or len(fut) < h:
                continue
            args = (ponto_de_partida(b, o), fut["dy"].values, fut["fx"].values, np.expm1(fut["dpib"].values / 100) * 100, fut["icbr"].values)
            er.append(alvo[fim] - bce.simular(None, *args)["tc_pib"][-1])
            ee.append(alvo[fim] - bce.simular(estimar(b, ate=o), *args)["tc_pib"][-1])
            ep.append(alvo[fim] - alvo[o])
        rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None  # noqa: E731
        out[h] = {"razoes": rm(er), "elasticidades": rm(ee), "passeio": rm(ep), "n": len(er)}
    return out

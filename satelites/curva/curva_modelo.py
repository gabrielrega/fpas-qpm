"""Contas do satélite de curva de juros: curvas prefixada e real pelo modelo
de Nelson-Siegel, prêmio de prazo em relação à Selic esperada no Focus,
inflação implícita e projeção pelo Nelson-Siegel dinâmico (Diebold-Li).

Frequência mensal (último dia útil de cada mês). Taxas em % a.a. (base 252
nos títulos; prazos em anos corridos).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as fdados

LAMBDA = 0.7308
"""Decaimento do Nelson-Siegel por ano (Diebold e Li, 2006: 0,0609 por mês),
fixo: com ele, a curvatura tem carga máxima perto de 2,5 anos."""

PRAZOS_PRE = (1, 2, 3, 5)
"""Prazos da curva prefixada reportados, em anos."""

PRAZOS_REAL = (2, 5, 10)
"""Prazos da curva real (IPCA+) reportados, em anos."""

PRE = ("LTN", "NTN-F")
"""Títulos da curva prefixada."""

REAL = ("NTN-B Principal", "NTN-B")
"""Títulos da curva real."""

INICIO = "2010-01"
"""Primeiro mês da amostra."""


def coleta():
    """Baixa as taxas do Tesouro Direto, a Selic e as medianas do Focus.

    Returns
    -------
    dict
        ``td`` (tabela de `fpas.dados.tesouro_direto`), ``selic`` (meta da
        Selic, diária, % a.a.; SGS 432), ``focus`` (medianas anuais da Selic
        de fim de ano e do IPCA por data de coleta, desde 2010) e ``fontes``.
    """
    td, f_td = fdados.tesouro_direto()
    selic, f_s = fdados.serie_sgs(432, "01/01/2009")
    try:
        f = fdados.olinda("ExpectativasMercadoAnuais",
                          "(Indicador eq 'Selic' or Indicador eq 'IPCA') and baseCalculo eq 0 and Data ge '2010-01-01'",
                          "Indicador,Data,DataReferencia,Mediana")
        f["Data"] = pd.to_datetime(f["Data"])
        f["DataReferencia"] = f["DataReferencia"].astype(int)
        f_f = "BCB Focus (Olinda), medianas anuais da Selic e do IPCA"
    except Exception as e:  # noqa: BLE001 — sem Focus, não há prêmio de prazo
        f = pd.DataFrame(columns=["Indicador", "Data", "DataReferencia", "Mediana"])
        f_f = f"BCB Focus indisponível ({e})"
    return {"td": td, "selic": selic, "focus": f, "fontes": {"tesouro_direto": f_td, "selic": f_s, "focus": f_f}}


def cargas(tau, lam=LAMBDA):
    """Cargas do Nelson-Siegel.

    Parameters
    ----------
    tau : array_like
        Prazos, em anos.
    lam : float, default `LAMBDA`
        Decaimento, por ano.

    Returns
    -------
    numpy.ndarray
        Matriz ``(len(tau), 3)``: nível, inclinação e curvatura.
    """
    tau = np.asarray(tau, float)
    x = lam * tau
    f1 = (1 - np.exp(-x)) / x
    return np.column_stack([np.ones_like(tau), f1, f1 - np.exp(-x)])


def ajustar(td, tipos, minimo=4, prazo_min=0.25):
    """Fatores de Nelson-Siegel por mês.

    MQO das taxas de cada mês nas cargas de `cargas`, com o prazo até o
    vencimento. Os títulos com cupom (NTN-F, NTN-B) entram pela taxa interna
    de retorno no vencimento, aproximação que achata um pouco a ponta longa.

    Parameters
    ----------
    td : pandas.DataFrame
        Tabela do Tesouro Direto (`fpas.dados.tesouro_direto`).
    tipos : tuple of str
        Siglas usadas: ``("LTN", "NTN-F")`` (prefixada) ou
        ``("NTN-B Principal", "NTN-B")`` (real).
    minimo : int, default 4
        Títulos mínimos no mês.
    prazo_min : float, default 0.25
        Prazo mínimo, em anos (títulos perto do vencimento distorcem a ponta
        curta).

    Returns
    -------
    pandas.DataFrame
        Índice mensal (``PeriodIndex``); colunas ``nivel``, ``inclinacao``,
        ``curvatura``, ``n`` (títulos) e ``erro`` (raiz do erro quadrático
        médio do ajuste, p.p.).
    """
    t = td[td["tipo"].isin(tipos)].copy()
    t["tau"] = (pd.to_datetime(t["vencimento"]) - pd.to_datetime(t["data"])).dt.days / 365.25
    t = t[t["tau"] >= prazo_min]
    out = {}
    for d, g in t.groupby(pd.to_datetime(t["data"]).dt.to_period("M")):
        if len(g) < minimo:
            continue
        X = cargas(g["tau"].values)
        b, *_ = np.linalg.lstsq(X, g["taxa"].values, rcond=None)
        e = g["taxa"].values - X @ b
        out[d] = [*b, len(g), float(np.sqrt(np.mean(e ** 2)))]
    f = pd.DataFrame.from_dict(out, orient="index", columns=["nivel", "inclinacao", "curvatura", "n", "erro"]).sort_index()
    f.index = pd.PeriodIndex(f.index, freq="M")
    return f[f.index >= pd.Period(INICIO, "M")]


def taxas(fatores, prazos):
    """Taxas ajustadas nos prazos pedidos.

    Parameters
    ----------
    fatores : pandas.DataFrame
        Saída de `ajustar` (ou projeção dos fatores).
    prazos : iterable of float
        Prazos, em anos.

    Returns
    -------
    pandas.DataFrame
        Uma coluna por prazo (``"1a"``, ``"2a"``...), % a.a.
    """
    L = cargas(list(prazos))
    v = fatores[["nivel", "inclinacao", "curvatura"]].values @ L.T
    return pd.DataFrame(v, index=fatores.index, columns=[f"{p:g}a" for p in prazos])


def selic_esperada(focus, selic, mes, prazo):
    """Selic média esperada no Focus para os próximos ``prazo`` anos.

    A trajetória parte da meta da Selic no fim do mês e passa pelas medianas
    de fim de ano da última coleta do mês, com interpolação linear mensal;
    depois do último ano com mediana, fica constante.

    Parameters
    ----------
    focus : pandas.DataFrame
        Medianas anuais (`coleta`).
    selic : pandas.Series
        Meta da Selic, diária, % a.a.
    mes : pandas.Period
        Mês de referência.
    prazo : float
        Horizonte, em anos.

    Returns
    -------
    float
        Selic média esperada, % a.a. (``nan`` sem Focus no mês).
    """
    f = focus[(focus["Indicador"] == "Selic") & (focus["Data"].dt.to_period("M") == mes)]
    if f.empty:
        return np.nan
    f = f[f["Data"] == f["Data"].max()].set_index("DataReferencia")["Mediana"].astype(float).sort_index()
    s0 = float(selic[selic.index <= mes.to_timestamp(how="end")].iloc[-1])
    x = [0.0] + [(pd.Period(f"{a}-12", "M") - mes).n for a in f.index if pd.Period(f"{a}-12", "M") > mes]
    y = [s0] + [float(f[a]) for a in f.index if pd.Period(f"{a}-12", "M") > mes]
    meses = np.arange(1, int(round(12 * prazo)) + 1)
    return float(np.mean(np.interp(meses, x, y)))


def premios(pre, focus, selic, prazos=PRAZOS_PRE):
    """Prêmio de prazo: taxa prefixada menos a Selic média esperada.

    Parameters
    ----------
    pre : pandas.DataFrame
        Taxas prefixadas ajustadas (`taxas`), por mês.
    focus, selic
        Ver `selic_esperada`.
    prazos : iterable of float
        Prazos, em anos.

    Returns
    -------
    pandas.DataFrame
        Por mês: ``esp_<p>a`` (Selic média esperada) e ``premio_<p>a``
        (p.p.), para cada prazo. Aproximação aritmética (sem capitalização).
    """
    linhas = {}
    for m in pre.index:
        r = {}
        for p in prazos:
            e = selic_esperada(focus, selic, m, p)
            r[f"esp_{p:g}a"] = e
            r[f"premio_{p:g}a"] = pre.loc[m, f"{p:g}a"] - e
        linhas[m] = r
    return pd.DataFrame.from_dict(linhas, orient="index")


def var1(fatores):
    """AR(1) de cada fator de Nelson-Siegel (Diebold e Li).

    Parameters
    ----------
    fatores : pandas.DataFrame
        Saída de `ajustar`.

    Returns
    -------
    dict
        Por fator: ``c`` e ``phi`` (:math:`f_t = c + \\phi f_{t-1}`).
    """
    out = {}
    for k in ("nivel", "inclinacao", "curvatura"):
        s = fatores[k].dropna()
        X = np.column_stack([np.ones(len(s) - 1), s.values[:-1]])
        b, *_ = np.linalg.lstsq(X, s.values[1:], rcond=None)
        out[k] = {"c": float(b[0]), "phi": float(min(b[1], 0.995))}
    return out


def projetar(fatores, meses, coef=None):
    """Fatores projetados pelo AR(1) de cada um.

    Parameters
    ----------
    fatores : pandas.DataFrame
        Saída de `ajustar`.
    meses : int
        Meses à frente.
    coef : dict, optional
        Saída de `var1` (estimada se ausente).

    Returns
    -------
    pandas.DataFrame
        Fatores projetados, índice mensal.
    """
    coef = coef or var1(fatores)
    ult = fatores.iloc[-1]
    out = []
    v = {k: float(ult[k]) for k in coef}
    for _ in range(meses):
        v = {k: coef[k]["c"] + coef[k]["phi"] * v[k] for k in coef}
        out.append(v)
    return pd.DataFrame(out, index=pd.period_range(fatores.index[-1] + 1, periods=meses, freq="M"))


def avaliar(fatores, prazos=PRAZOS_PRE, horizontes=(3, 6, 12), inicio="2014-01"):
    """Erro fora da amostra do Nelson-Siegel dinâmico contra o passeio aleatório.

    Parameters
    ----------
    fatores : pandas.DataFrame
        Saída de `ajustar`.
    prazos : iterable of float
        Prazos avaliados, em anos.
    horizontes : iterable of int
        Horizontes, em meses.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        Por horizonte e prazo: ``modelo`` e ``passeio`` (RMSE, p.p.) e ``n``.
    """
    y = taxas(fatores, prazos)
    out = {}
    for h in horizontes:
        em = {p: [] for p in prazos}
        ep = {p: [] for p in prazos}
        for o in fatores.index[fatores.index >= pd.Period(inicio, "M")]:
            if (o + h) not in fatores.index:
                continue
            f = fatores.loc[:o]
            prev = taxas(projetar(f, h, var1(f)).iloc[[-1]], prazos).iloc[0]
            for p in prazos:
                c = f"{p:g}a"
                em[p].append(y.loc[o + h, c] - prev[c])
                ep[p].append(y.loc[o + h, c] - y.loc[o, c])
        rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None  # noqa: E731
        out[h] = {f"{p:g}a": {"modelo": rm(em[p]), "passeio": rm(ep[p]), "n": len(em[p])} for p in prazos}
    return out


def ipca_esperado(focus, mes, prazo):
    """IPCA médio esperado no Focus para os próximos ``prazo`` anos.

    Média das medianas anuais da última coleta do mês para os anos seguintes
    ao do mês (o ano corrente já está quase todo realizado no fim do ano);
    depois do último ano com mediana, a última.

    Parameters
    ----------
    focus : pandas.DataFrame
        Medianas anuais (`coleta`).
    mes : pandas.Period
        Mês de referência.
    prazo : int
        Horizonte, em anos.

    Returns
    -------
    float
        IPCA médio esperado, % a.a. (``nan`` sem Focus no mês).
    """
    f = focus[(focus["Indicador"] == "IPCA") & (focus["Data"].dt.to_period("M") == mes)]
    if f.empty:
        return np.nan
    f = f[f["Data"] == f["Data"].max()].set_index("DataReferencia")["Mediana"].astype(float).sort_index()
    anos = [mes.year + k for k in range(1, prazo + 1)]
    return float(np.mean([f.get(a, f.iloc[-1]) for a in anos]))


def implicita(pre, real):
    """Inflação implícita: :math:`(1 + i)/(1 + r) - 1`, em %.

    Parameters
    ----------
    pre, real : float or array_like
        Taxas prefixada e real no mesmo prazo, % a.a.

    Returns
    -------
    float or numpy.ndarray
        Inflação implícita, % a.a.
    """
    return ((1 + np.asarray(pre) / 100) / (1 + np.asarray(real) / 100) - 1) * 100

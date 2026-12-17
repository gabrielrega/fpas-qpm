"""Modelo do satélite de risco de recessão.

Probabilidade de o Brasil estar em recessão, pela datação do Codace (FGV), no
trimestre seguinte e em algum dos 4 trimestres seguintes, por logits com
poucos indicadores trimestrais públicos: crescimento do PIB em 4 trimestres e
confiança do consumidor (variação em 4 trimestres). Com cinco recessões desde
1999, os modelos são de poucos regressores e a avaliação fora da amostra pelo
escore de Brier contra a frequência histórica é o guia.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados

RECESSOES = [("2001Q2", "2001Q4"), ("2003Q1", "2003Q2"), ("2008Q4", "2009Q1"), ("2014Q2", "2016Q4"), ("2020Q1", "2020Q2")]
"""Trimestres em recessão desde 1999 pela datação do Codace (do trimestre seguinte ao pico até o vale)."""

ULTIMA_DATACAO = "2026Q3"
"""Último trimestre coberto pelas datações do Codace usadas (sem recessão depois de 2020T2)."""

SGS = {"pib": 22109, "confianca": 4393, "selic": 4189}
"""SGS: PIB dessazonalizado (índice, trimestral), confiança do consumidor
(Fecomercio-SP, índice, mensal) e Selic (% a.a., mensal)."""

MODELOS = {1: ["pib", "confianca"], 4: ["confianca"]}
"""Horizonte (trimestres) → regressores do logit."""

INICIO = "1999Q1"
"""Início da amostra."""

INICIO_OOS = "2012Q1"
"""Primeira origem da avaliação fora da amostra."""


def coleta():
    """Indicadores trimestrais (SGS, com cópia local).

    Returns
    -------
    dict
        ``X`` (DataFrame trimestral com ``pib``, crescimento em 4 trimestres,
        %; ``confianca``, 100·Δ4 log; ``dselic``, variação em 4 trimestres,
        p.p.) e ``fontes``.
    """
    s, fontes = {}, {}
    for k, c in SGS.items():
        s[k], fontes[f"SGS {c}"] = fdados.serie_sgs(c, "01/01/1996")

    def tri(x, como="mean"):
        x = pd.Series(x.values, index=pd.DatetimeIndex(x.index))
        return getattr(x.resample("QS"), como)().to_period("Q")
    pib = tri(s["pib"], "last")
    conf = tri(s["confianca"])
    selic = tri(s["selic"])
    X = pd.DataFrame({"pib": 100 * (pib / pib.shift(4) - 1), "confianca": 100 * np.log(conf / conf.shift(4)),
                      "dselic": selic - selic.shift(4)})
    return {"X": X.loc[INICIO:], "fontes": fontes}


def em_recessao(indice):
    """Indicador de recessão por trimestre (1 em recessão).

    Parameters
    ----------
    indice : pandas.PeriodIndex
        Trimestres.

    Returns
    -------
    pandas.Series
        0 ou 1; ``NaN`` depois de `ULTIMA_DATACAO`.
    """
    r = pd.Series(0.0, index=indice)
    for a, b in RECESSOES:
        r[(r.index >= pd.Period(a, freq="Q")) & (r.index <= pd.Period(b, freq="Q"))] = 1.0
    r[r.index > pd.Period(ULTIMA_DATACAO, freq="Q")] = np.nan
    return r


def alvo(indice, h):
    """Recessão em algum dos `h` trimestres seguintes.

    Parameters
    ----------
    indice : pandas.PeriodIndex
        Trimestres.
    h : int
        Horizonte.

    Returns
    -------
    pandas.Series
        0 ou 1, ``NaN`` quando a janela passa de `ULTIMA_DATACAO`.
    """
    ext = pd.period_range(indice.min(), indice.max() + h, freq="Q")
    r = em_recessao(ext)
    return pd.Series([r.loc[t + 1:t + h].max(skipna=False) for t in indice], index=indice)


def ajustar(X, h, ate=None):
    """Logit do horizonte `h` com os alvos conhecidos até `ate`.

    Parameters
    ----------
    X : pandas.DataFrame
        ``X`` de `coleta`.
    h : int
        Horizonte (chave de `MODELOS`).
    ate : pandas.Period, optional
        Origem: usa alvos cuja janela termina até ela.

    Returns
    -------
    statsmodels results or None
        ``None`` se a amostra não tem recessão.
    """
    cols = MODELOS[h]
    d = X[cols].assign(y=alvo(X.index, h))
    if ate is not None:
        d = d[d.index <= ate - h]
    d = d.dropna()
    if d["y"].sum() < 1:
        return None
    return sm.Logit(d["y"], sm.add_constant(d[cols])).fit(disp=0)


def probabilidade(m, X, t, h):
    """Probabilidade de recessão do logit `m` no trimestre `t`.

    Parameters
    ----------
    m : statsmodels results
        Saída de `ajustar`.
    X : pandas.DataFrame
        ``X`` de `coleta`.
    t : pandas.Period
        Trimestre dos regressores.
    h : int
        Horizonte (chave de `MODELOS`).

    Returns
    -------
    float
        Entre 0 e 1.
    """
    x = X.loc[t, MODELOS[h]].to_numpy(float)
    return float(m.predict(np.r_[1.0, x].reshape(1, -1))[0])


def avaliar(X, h, inicio=INICIO_OOS):
    """Escore de Brier fora da amostra contra a frequência histórica.

    Parameters
    ----------
    X : pandas.DataFrame
        ``X`` de `coleta`.
    h : int
        Horizonte.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        ``brier`` (modelo), ``brier_freq`` (frequência histórica até a
        origem), ``n``, ``probs`` (Series da probabilidade na hora) e
        ``recessoes`` (alvos com recessão avaliados).
    """
    y = alvo(X.index, h)
    P, B, Y, idx = [], [], [], []
    for t in X.index[X.index >= pd.Period(inicio, freq="Q")]:
        if not np.isfinite(y.get(t, np.nan)) or X.loc[t, MODELOS[h]].isna().any():
            continue
        m = ajustar(X, h, t)
        if m is None:
            continue
        P.append(probabilidade(m, X, t, h))
        B.append(float(y[(y.index <= t - h)].dropna().mean()))
        Y.append(float(y[t]))
        idx.append(t)
    P, B, Y = map(np.array, (P, B, Y))
    return {"brier": float(np.mean((P - Y) ** 2)), "brier_freq": float(np.mean((B - Y) ** 2)), "n": len(Y),
            "probs": pd.Series(P, index=pd.PeriodIndex(idx, freq="Q")), "recessoes": int(Y.sum())}


def atual(X, h):
    """Probabilidade no último trimestre com os indicadores do modelo.

    Parameters
    ----------
    X : pandas.DataFrame
        ``X`` de `coleta`.
    h : int
        Horizonte.

    Returns
    -------
    dict
        ``trimestre``, ``prob`` (0 a 1), ``coef`` e ``freq`` (frequência
        histórica do alvo).
    """
    m = ajustar(X, h)
    t = X[MODELOS[h]].dropna().index[-1]
    return {"trimestre": str(t), "prob": probabilidade(m, X, t, h), "coef": {k: float(v) for k, v in m.params.items()},
            "freq": float(alvo(X.index, h).dropna().mean())}

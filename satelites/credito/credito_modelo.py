"""Contas do satélite de crédito e condições financeiras: índice de condições
financeiras (ICF), a parte dele que vai além da Selic e a projeção do spread
médio do crédito.

Séries mensais do SGS agregadas por trimestre (média do trimestre; concessões
somadas e deflacionadas pelo IPCA).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as fdados

SERIES = {
    "spread": 20783,     # spread médio das operações de crédito, total, p.p.
    "icc": 25351,        # indicador de custo do crédito (ICC), total, % a.a.
    "conc": 20631,       # concessões de crédito, total, R$ milhões no mês
    "inad": 21082,       # inadimplência da carteira (atraso > 90 dias), total, %
    "cred_pib": 20622,   # saldo da carteira de crédito, % do PIB
    "selic": 4189,       # Selic efetiva, média do mês, % a.a.
    "ipca": 433,         # IPCA, variação mensal, %
    "ibc": 24364,        # IBC-Br dessazonalizado, índice
}
"""Séries do SGS usadas pelo satélite (código e conceito)."""

COMPONENTES = {"spr": 1, "inad": 1, "conc": -1, "cred": -1}
"""Componentes do ICF e o sinal com que entram (+ = condições mais apertadas):
spread, inadimplência, crescimento real das concessões em 4 trimestres e
variação do crédito/PIB em 4 trimestres."""

INICIO = "2012Q1"
"""Início da amostra do ICF (as séries de crédito começam em 2011; as variações
em 4 trimestres, um ano depois)."""

N_TRI = 8
"""Trimestres projetados para o spread."""

EXCLUIR = ("2020Q1", "2021Q4")
"""Trimestres fora das estimações e da avaliação (pandemia)."""


def coleta():
    """Baixa as séries do SGS e as medianas anuais do Focus para a Selic.

    Returns
    -------
    dict
        ``series`` (pandas.Series mensais, na unidade do SGS), ``fontes`` e
        ``focus`` (Selic de fim de ano por ano, última coleta; vazio se o
        Focus falhar).
    """
    series, fontes = {}, {}
    for nome, cod in SERIES.items():
        series[nome], fontes[nome] = fdados.serie_sgs(cod)
    try:
        f = fdados.olinda("ExpectativasMercadoAnuais",
                          "Indicador eq 'Selic' and baseCalculo eq 0 and Data ge '"
                          + (pd.Timestamp.today() - pd.Timedelta(days=30)).strftime("%Y-%m-%d") + "'",
                          "Indicador,Data,DataReferencia,Mediana")
        f = f[f["Data"] == f["Data"].max()].copy()
        f["DataReferencia"] = f["DataReferencia"].astype(int)
        fontes["focus"] = "BCB Focus (Olinda), " + str(f["Data"].max())
    except Exception as e:  # noqa: BLE001 — sem Focus, a Selic fica constante no modo independente
        f = pd.DataFrame(columns=["Indicador", "Data", "DataReferencia", "Mediana"])
        fontes["focus"] = f"BCB Focus indisponível ({e})"
    return {"series": series, "fontes": fontes, "focus": f}


def _mensal(s):
    s = s.copy()
    s.index = pd.DatetimeIndex(s.index).to_period("M")
    return s


def _hp(y, lam=1600.0):
    n = len(y)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = [1.0, -2.0, 1.0]
    return np.linalg.solve(np.eye(n) + lam * D.T @ D, y)


def trimestral(series):
    """Base trimestral.

    Parameters
    ----------
    series : dict of pandas.Series
        Séries mensais de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral; ``spr`` (spread, p.p.), ``icc`` (% a.a.), ``inad``
        (%), ``cred_pib`` (% do PIB), ``conc`` (crescimento real das
        concessões em 4 trimestres, %), ``cred`` (variação do crédito/PIB em 4
        trimestres, p.p.), ``selic`` (% a.a.), ``ipca12`` (IPCA em 12 meses,
        %), ``rr`` (Selic menos IPCA em 12 meses, p.p.) e ``hiato`` (hiato do
        IBC-Br pelo filtro HP, %). Só trimestres completos.
    """
    def media(nome):
        s = _mensal(series[nome])
        q = s.groupby(s.index.asfreq("Q")).agg(["mean", "count"])
        return q["mean"].where(q["count"] == 3)

    ipca = _mensal(series["ipca"])
    indice = np.exp(np.log1p(ipca / 100).cumsum())
    conc = _mensal(series["conc"])
    real = (conc / indice.reindex(conc.index)).dropna()
    rq = real.groupby(real.index.asfreq("Q")).agg(["sum", "count"])
    rq = rq["sum"].where(rq["count"] == 3)
    b = pd.DataFrame({"spr": media("spread"), "icc": media("icc"), "inad": media("inad"), "cred_pib": media("cred_pib"),
                      "selic": media("selic")})
    b["conc"] = 100 * (rq / rq.shift(4) - 1)
    b["cred"] = b["cred_pib"].diff(4)
    i12 = (np.exp(np.log1p(ipca / 100).rolling(12).sum()) - 1) * 100
    b["ipca12"] = i12.groupby(i12.index.asfreq("Q")).last()
    b["rr"] = b["selic"] - b["ipca12"]
    ibc = media("ibc").dropna()
    ly = 100 * np.log(ibc)
    b["hiato"] = pd.Series(ly.values - _hp(ly.values), index=ly.index)
    return b.sort_index()


def _sem_pandemia(idx):
    return (idx < pd.Period(EXCLUIR[0], "Q")) | (idx > pd.Period(EXCLUIR[1], "Q"))


def icf(b, inicio=INICIO):
    """Índice de condições financeiras e a parte além da Selic.

    Componentes padronizados (média 0, desvio 1 na amostra desde `inicio`, sem
    2020–21 no cálculo da média e do desvio), com o sinal de `COMPONENTES`. O
    ICF é o primeiro componente principal, com sinal tal que o spread entra com
    peso positivo (+ = apertado), em desvios-padrão. A parte além da Selic é o
    resíduo da regressão do ICF no juro real (Selic menos IPCA em 12 meses)
    corrente e defasado um trimestre.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    inicio : str
        Primeiro trimestre.

    Returns
    -------
    tuple
        ``(df, info)``: ``df`` com os componentes padronizados, ``icf``,
        ``icf_selic`` (parte explicada pelo juro real) e ``icf_alem``
        (resíduo); ``info`` com ``pesos`` (por componente), ``var`` (fração da
        variância explicada) e ``beta`` (coeficientes do juro real).
    """
    x = b.loc[pd.Period(inicio, "Q"):, list(COMPONENTES)].dropna()
    ref = x[_sem_pandemia(x.index)]
    z = (x - ref.mean()) / ref.std()
    for k, s in COMPONENTES.items():
        z[k] = s * z[k]
    zr = z[_sem_pandemia(z.index)]
    val, vec = np.linalg.eigh(np.cov(zr.values.T))
    w = vec[:, -1]
    if w[list(COMPONENTES).index("spr")] < 0:
        w = -w
    w = w / np.abs(w).sum()
    out = z.copy()
    out["icf"] = z.values @ w
    out["icf"] = out["icf"] / out["icf"][_sem_pandemia(out.index)].std()
    rr = b["rr"].reindex(out.index)
    X = pd.DataFrame({"c": 1.0, "rr": rr, "rr1": b["rr"].shift(1).reindex(out.index)})
    m = X.notna().all(axis=1) & _sem_pandemia(out.index)
    beta, *_ = np.linalg.lstsq(X[m].values, out.loc[m, "icf"].values, rcond=None)
    out["icf_selic"] = X.values @ beta
    out["icf_alem"] = out["icf"] - out["icf_selic"]
    return out, {"pesos": dict(zip(COMPONENTES, map(float, w))), "var": float(val[-1] / val.sum()),
                 "beta": dict(zip(["const", "rr", "rr1"], map(float, beta)))}


def _mqo(y, X):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta


def avaliar_hiato(b, I, horizontes=(1, 2, 4), inicio="2015Q1"):
    """O ICF além da Selic ajuda a prever o hiato?

    Projeção direta do hiato do IBC-Br em cada horizonte: modelo base com o
    hiato e o juro real na origem; modelo com o ICF além da Selic também.
    Estimação recursiva só com dados até a origem; sem 2020–21.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    I : pandas.DataFrame
        Saída de `icf`.
    horizontes : tuple of int
        Horizontes, em trimestres.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        Por horizonte: ``base`` e ``icf`` (RMSE, p.p. de hiato) e ``n``.
    """
    d = pd.DataFrame({"h": b["hiato"], "rr": b["rr"], "icf": I["icf_alem"]}).dropna()
    out = {}
    for h in horizontes:
        e0, e1 = [], []
        alvo = d["h"].shift(-h)
        for o in d.index[d.index >= pd.Period(inicio, "Q")]:
            if (o + h) not in d.index or not _sem_pandemia(pd.PeriodIndex([o + h]))[0]:
                continue
            tr = d.loc[:o - h]
            tr = tr[_sem_pandemia(tr.index)]
            y = alvo.reindex(tr.index).values
            ok = ~np.isnan(y)
            if ok.sum() < 12:
                continue
            X0 = np.column_stack([np.ones(ok.sum()), tr["h"].values[ok], tr["rr"].values[ok]])
            X1 = np.column_stack([X0, tr["icf"].values[ok]])
            b0, b1 = _mqo(y[ok], X0), _mqo(y[ok], X1)
            x0 = np.array([1.0, d.loc[o, "h"], d.loc[o, "rr"]])
            real = d.loc[o + h, "h"]
            e0.append(real - x0 @ b0)
            e1.append(real - np.append(x0, d.loc[o, "icf"]) @ b1)
        rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None  # noqa: E731
        out[h] = {"base": rm(e0), "icf": rm(e1), "n": len(e0)}
    return out


def _regs_spread(b, h, ate=None):
    d = pd.DataFrame({"dy": b["spr"].shift(-h) - b["spr"], "dsf": b["selic"].shift(-h) - b["selic"]})
    tr = d.dropna()
    if ate is not None:
        tr = tr.loc[:ate - h]
    tr = tr[_sem_pandemia(tr.index) & _sem_pandemia(tr.index + h)]
    return float(_mqo(tr["dy"].values, tr[["dsf"]].values)[0])


def repasse(b, n=N_TRI):
    """Repasse da Selic ao spread por horizonte.

    MQO sem constante de :math:`s_{t+h} - s_t` em :math:`i_{t+h} - i_t` (spread
    e Selic médios do trimestre), sem 2020–21. Sem constante porque a queda
    do spread na amostra não deve virar tendência projetada.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    n : int
        Horizonte máximo, em trimestres.

    Returns
    -------
    dict
        Coeficiente por horizonte (p.p. de spread por p.p. de Selic).
    """
    return {h: _regs_spread(b, h) for h in range(1, n + 1)}


def selic_focus(focus, trimestres, ultima):
    """Trajetória trimestral da Selic pelas medianas do Focus.

    A mediana de cada ano vale para o 4º trimestre (Selic de fim de ano);
    entre a última média observada e os 4º trimestres, interpolação linear.

    Parameters
    ----------
    focus : pandas.DataFrame
        Medianas anuais do Focus para a Selic (``DataReferencia``,
        ``Mediana``).
    trimestres : list of pandas.Period
        Trimestres da projeção.
    ultima : tuple
        ``(trimestre, valor)`` da última Selic média observada, % a.a.

    Returns
    -------
    numpy.ndarray
        Selic por trimestre, % a.a.
    """
    s = focus.set_index("DataReferencia")["Mediana"].astype(float).sort_index()
    x = [ultima[0].ordinal] + [pd.Period(f"{a}Q4", "Q").ordinal for a in s.index if pd.Period(f"{a}Q4", "Q") > ultima[0]]
    y = [ultima[1]] + [float(s[a]) for a in s.index if pd.Period(f"{a}Q4", "Q") > ultima[0]]
    return np.array([float(np.interp(q.ordinal, x, y)) for q in trimestres])


def projetar_spread(b, selic, beta=None):
    r"""Spread projetado, condicional à trajetória da Selic.

    :math:`s_{t+h} = s_t + \beta_h\,(i_{t+h} - i_t)`, com :math:`\beta_h` de
    `repasse`.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    selic : array_like
        Selic média por trimestre a partir do trimestre seguinte ao último com
        spread, % a.a.
    beta : dict, optional
        Saída de `repasse` (calculada se ausente).

    Returns
    -------
    pandas.Series
        Spread projetado, p.p., índice trimestral.
    """
    q0 = b["spr"].dropna().index[-1]
    beta = beta or repasse(b, len(selic))
    i0 = float(b.loc[q0, "selic"])
    vals = [float(b.loc[q0, "spr"] + beta[h] * (selic[h - 1] - i0)) for h in range(1, len(selic) + 1)]
    return pd.Series(vals, index=pd.PeriodIndex([q0 + h for h in range(1, len(selic) + 1)], freq="Q"))


def avaliar_spread(b, horizontes=range(1, N_TRI + 1), inicio="2015Q1"):
    """Erro fora da amostra do spread contra o passeio aleatório.

    Condicional à Selic realizada no horizonte (a projeção do satélite é
    condicional à trajetória da Selic do Focus ou da casa); o coeficiente é
    reestimado só com dados até a origem. Sem alvos em 2020–21.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    horizontes : iterable of int
        Horizontes, em trimestres.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        Por horizonte: ``modelo`` e ``passeio`` (RMSE, p.p.) e ``n``.
    """
    s = b["spr"].dropna()
    out = {}
    for h in horizontes:
        em, ep = [], []
        for o in s.index[s.index >= pd.Period(inicio, "Q")]:
            if (o + h) not in s.index or not _sem_pandemia(pd.PeriodIndex([o + h]))[0]:
                continue
            beta = _regs_spread(b, h, ate=o)
            prev = s.loc[o] + beta * (b.loc[o + h, "selic"] - b.loc[o, "selic"])
            em.append(s.loc[o + h] - prev)
            ep.append(s.loc[o + h] - s.loc[o])
        rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None  # noqa: E731
        out[h] = {"modelo": rm(em), "passeio": rm(ep), "n": len(em)}
    return out

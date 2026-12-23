"""Contas do satélite de commodities e IGPs: Índice de Commodities Brasil
(IC-Br) em dólares e em reais, e projeção mensal do IGP-M por uma ponte com o
IC-Br em reais e o IPCA.

Frequência mensal. Variações em % ao mês; índices em pontos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as fdados

SERIES = {
    "igpm": 189,         # IGP-M, variação mensal, %
    "ipa": 225,          # IPA-DI, variação mensal, %
    "icbr": 27574,       # IC-Br em reais, total, índice
    "agro": 27575,       # IC-Br agropecuária (reais), índice
    "metal": 27576,      # IC-Br metal (reais), índice
    "energia": 27577,    # IC-Br energia (reais), índice
    "icbr_usd": 29042,   # IC-Br em dólares, total, índice
    "ipca": 433,         # IPCA, variação mensal, %
    "ptax": 3698,        # dólar PTAX, venda, média do mês, R$/US$
}
"""Séries do SGS usadas pelo satélite (código e conceito)."""

IPP = {33586: "Indústria geral", 33585: "Bens intermediários", 33583: "Bens de capital", 33580: "Bens de consumo duráveis",
       33579: "Bens de consumo semi e não duráveis"}
"""Categorias econômicas do Índice de Preços ao Produtor do IBGE (tabela 6904, classificação 543)."""

INICIO = "2005-01"
"""Início da amostra da ponte."""

EXCLUIR = ("2020-03", "2021-12")
"""Meses fora da estimação (pandemia: o IGP-M passou de 30% em 12 meses)."""


def coleta():
    """Baixa as séries do SGS e as medianas do Focus.

    Returns
    -------
    dict
        ``series`` (pandas.Series mensais do SGS), ``focus`` (medianas anuais de
        IGP-M, IPCA e câmbio de fim de ano, última coleta), ``focus12``
        (IGP-M esperado para os próximos 12 meses, média mensal da série
        suavizada, %), ``ipp`` (saída de `ipp`, ou ``None``) e ``fontes``.
    """
    series, fontes = {}, {}
    for nome, cod in SERIES.items():
        series[nome], fontes[nome] = fdados.serie_sgs(cod)
    try:
        f = fdados.olinda("ExpectativasMercadoAnuais",
                          "(Indicador eq 'IGP-M' or Indicador eq 'IPCA' or Indicador eq 'Câmbio') and baseCalculo eq 0 and Data ge '"
                          + (pd.Timestamp.today() - pd.Timedelta(days=30)).strftime("%Y-%m-%d") + "'",
                          "Indicador,Data,DataReferencia,Mediana")
        f = f[f["Data"] == f["Data"].max()].copy()
        f["DataReferencia"] = f["DataReferencia"].astype(int)
        fontes["focus"] = "BCB Focus (Olinda), " + str(f["Data"].max())
    except Exception as e:  # noqa: BLE001
        f = pd.DataFrame(columns=["Indicador", "Data", "DataReferencia", "Mediana"])
        fontes["focus"] = f"BCB Focus indisponível ({e})"
    try:
        g = fdados.olinda("ExpectativasMercadoInflacao12Meses", "Indicador eq 'IGP-M' and Suavizada eq 'S' and baseCalculo eq 0",
                          "Data,Mediana")
        g["Data"] = pd.to_datetime(g["Data"])
        f12 = g.groupby(g["Data"].dt.to_period("M"))["Mediana"].mean()
    except Exception:  # noqa: BLE001 — o Focus 12 meses só entra na comparação
        f12 = pd.Series(dtype=float)
    try:
        pp, fontes["IPP por categoria"] = ipp()
    except Exception as e:  # noqa: BLE001 — só acompanhamento
        pp, fontes["IPP por categoria"] = None, f"IBGE SIDRA indisponível ({e})"
    return {"series": series, "focus": f, "focus12": f12, "ipp": pp, "fontes": fontes}


def ipp():
    """Índice de Preços ao Produtor por categoria econômica, com cópia local.

    Substitui o IPA por estágio de processamento, que a FGV não publica em
    série aberta (ADR 0071).

    Returns
    -------
    dados : pandas.DataFrame
        Mensal desde dez/2013, número-índice (dez/2018 = 100), uma coluna por
        código de `IPP`.
    fonte : str
        Fonte efetiva.
    """
    x, f = fdados.tabela_sidra("ipp_categorias", 6904, 10008, 543, list(IPP))
    p = x.assign(categoria=x["categoria"].astype(int)).pivot_table(index="periodo", columns="categoria", values="valor")
    p.index = pd.PeriodIndex([f"{str(s)[:4]}-{str(s)[4:6]}" for s in p.index], freq="M")
    return p[list(IPP)], f


def tabela_ipp(p):
    """Variações do IPP por categoria no último mês.

    Parameters
    ----------
    p : pandas.DataFrame
        Saída de `ipp`.

    Returns
    -------
    list of list
        Categoria e variação no mês, em 3 e em 12 meses, %.
    """
    v = lambda c, k: round(100 * float(p[c].iloc[-1] / p[c].iloc[-1 - k] - 1), 2)  # noqa: E731
    return [[IPP[c], v(c, 1), v(c, 3), v(c, 12)] for c in p]


def mensal(series):
    """Base mensal.

    Parameters
    ----------
    series : dict of pandas.Series
        Séries de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Índice mensal; as séries do SGS e ``dl_icbr``, ``dl_usd`` e ``dl_fx``
        (variação logarítmica mensal do IC-Br em reais, em dólares e da PTAX,
        × 100).
    """
    d = {}
    for k, s in series.items():
        s = s.copy()
        s.index = pd.DatetimeIndex(s.index).to_period("M")
        d[k] = s
    b = pd.DataFrame(d).sort_index()
    b["dl_icbr"] = 100 * np.log(b["icbr"]).diff()
    b["dl_usd"] = 100 * np.log(b["icbr_usd"]).diff()
    b["dl_fx"] = 100 * np.log(b["ptax"]).diff()
    return b


def _amostra(b, ate=None):
    x = pd.DataFrame({"y": b["igpm"], "y1": b["igpm"].shift(1), "ic0": b["dl_icbr"], "ic1": b["dl_icbr"].shift(1),
                      "ipca": b["ipca"]}).loc[INICIO:]
    if ate is not None:
        x = x.loc[:ate]
    x = x.dropna()
    return x[(x.index < pd.Period(EXCLUIR[0], "M")) | (x.index > pd.Period(EXCLUIR[1], "M"))]


def estimar(b, ate=None):
    r"""Ponte do IGP-M.

    MQO de :math:`g_t = c + \rho\,g_{t-1} + \beta_0\,\Delta ic_t + \beta_1\,\Delta ic_{t-1} + \gamma\,\pi_t`,
    com :math:`g` o IGP-M mensal, :math:`\Delta ic` a variação do IC-Br em
    reais e :math:`\pi` o IPCA mensal, sem 2020–21.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `mensal`.
    ate : pandas.Period, optional
        Último mês usado.

    Returns
    -------
    dict
        Coeficientes ``c``, ``rho``, ``b0``, ``b1`` e ``gamma``.
    """
    x = _amostra(b, ate)
    X = np.column_stack([np.ones(len(x)), x["y1"], x["ic0"], x["ic1"], x["ipca"]])
    p, *_ = np.linalg.lstsq(X, x["y"].values, rcond=None)
    return dict(zip(["c", "rho", "b0", "b1", "gamma"], map(float, p)))


def projetar(b, p, dic, ipca, ate=None):
    """IGP-M mensal projetado.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `mensal`.
    p : dict
        Coeficientes de `estimar`.
    dic : array_like
        Variação mensal do IC-Br em reais nos meses projetados (log × 100).
    ipca : array_like
        IPCA mensal nos meses projetados, %.
    ate : pandas.Period, optional
        Origem (último mês observado); o último com IGP-M se ausente.

    Returns
    -------
    numpy.ndarray
        IGP-M mensal projetado, %.
    """
    o = ate or b["igpm"].dropna().index[-1]
    g, ic_ant = float(b.loc[o, "igpm"]), float(b.loc[o, "dl_icbr"])
    out = []
    for d, pi in zip(dic, ipca):
        g = p["c"] + p["rho"] * g + p["b0"] * d + p["b1"] * ic_ant + p["gamma"] * pi
        ic_ant = d
        out.append(g)
    return np.array(out)


def acumulado(mensais):
    """Variação acumulada de variações mensais.

    Parameters
    ----------
    mensais : array_like
        Variações mensais, %.

    Returns
    -------
    float
        Variação acumulada, %.
    """
    return float((np.prod(1 + np.asarray(mensais) / 100) - 1) * 100)


def caminhos(b, focus, meses):
    """Premissas mensais: IC-Br em dólares parado, câmbio e IPCA do Focus.

    O câmbio vai da última PTAX média à mediana de fim de ano do Focus, com
    interpolação linear mensal; o IPCA mensal é a mediana anual do Focus
    distribuída igualmente pelos meses do ano. O IC-Br em reais varia só com
    o câmbio (passeio aleatório nos preços em dólares).

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `mensal`.
    focus : pandas.DataFrame
        Medianas anuais (`coleta`).
    meses : list of pandas.Period
        Meses projetados.

    Returns
    -------
    tuple of numpy.ndarray
        ``(dic, ipca, cambio)``: variação do IC-Br em reais (log × 100), IPCA
        mensal (%) e câmbio (R$/US$).
    """
    o = b["ptax"].dropna().index[-1]
    fx0 = float(b.loc[o, "ptax"])

    def anual(ind):
        return focus[focus["Indicador"] == ind].set_index("DataReferencia")["Mediana"].astype(float).sort_index()
    fc = anual("Câmbio")
    x = [o.ordinal] + [pd.Period(f"{a}-12", "M").ordinal for a in fc.index if pd.Period(f"{a}-12", "M") > o]
    y = [fx0] + [float(fc[a]) for a in fc.index if pd.Period(f"{a}-12", "M") > o]
    fx = np.array([float(np.interp(m.ordinal, x, y)) for m in meses])
    dic = 100 * np.diff(np.log(np.concatenate([[fx0], fx])))
    fi = anual("IPCA")
    ultimo = float(b["ipca"].dropna().iloc[-12:].mean())
    ip = b["ipca"].dropna()
    ipca = []
    for m in meses:
        if m.year not in fi.index:
            ipca.append(ultimo)
            continue
        feitos = ip[(ip.index.year == m.year)]
        resto = 12 - len(feitos)
        alvo = (1 + fi[m.year] / 100) / np.prod(1 + feitos.values / 100)
        ipca.append(((alvo ** (1 / resto)) - 1) * 100 if resto > 0 else ultimo)
    return dic, np.array(ipca), fx


def caminhos_casa(b, casa, meses):
    """Premissas mensais pela projeção da casa: câmbio (``S``) e IPCA (``DLA_CPI``).

    O câmbio trimestral vale no mês do meio do trimestre, com interpolação
    linear; o IPCA mensal é o trimestral anualizado convertido para o mês.
    O IC-Br em reais varia só com o câmbio.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `mensal`.
    casa : dict
        Resultado congelado, com ``S`` (R$/US$) e ``DLA_CPI`` (% a.a.).
    meses : list of pandas.Period
        Meses projetados.

    Returns
    -------
    tuple of numpy.ndarray
        ``(dic, ipca, cambio)``, como em `caminhos`.
    """
    tri = [pd.Period(q, "Q") for q in casa["trimestres_proj"]]
    o = b["ptax"].dropna().index[-1]
    fx0 = float(b.loc[o, "ptax"])
    x = [o.ordinal] + [q.asfreq("M", "start").ordinal + 1 for q in tri if q.asfreq("M", "start") + 1 > o]
    y = [fx0] + [float(v) for q, v in zip(tri, casa["projecao"]["S"]) if q.asfreq("M", "start") + 1 > o]
    fx = np.array([float(np.interp(m.ordinal, x, y)) for m in meses])
    dic = 100 * np.diff(np.log(np.concatenate([[fx0], fx])))
    dla = dict(zip(tri, casa["projecao"]["DLA_CPI"]))
    ult = float(casa["projecao"]["DLA_CPI"][-1])
    ipca = np.array([((1 + dla.get(m.asfreq("Q"), ult) / 100) ** (1 / 12) - 1) * 100 for m in meses])
    return dic, ipca, fx


def avaliar(b, focus12=None, inicio="2012-01", h=12):
    """IGP-M em 12 meses à frente, fora da amostra.

    Em cada origem, a ponte é reestimada com dados até ela e projetada com
    premissas disponíveis na hora: IC-Br em reais parado e IPCA igual à média
    dos últimos 12 meses. Compara com o passeio aleatório (IGP-M dos últimos
    12 meses) e com a mediana do Focus para os 12 meses seguintes. Sem alvos
    entre 2020 e 2021.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `mensal`.
    focus12 : pandas.Series, optional
        IGP-M esperado para 12 meses no Focus, por mês.
    inicio : str
        Primeira origem.
    h : int
        Horizonte, em meses.

    Returns
    -------
    dict
        RMSE (p.p.) de ``ponte``, ``passeio`` e ``focus`` e ``n``.
    """
    g = b["igpm"].dropna()
    e = {"ponte": [], "passeio": [], "focus": []}
    for o in g.index[g.index >= pd.Period(inicio, "M")]:
        alvo = o + h
        if alvo not in g.index or pd.Period(EXCLUIR[0], "M") <= alvo <= pd.Period(EXCLUIR[1], "M") + 12:
            continue
        real = acumulado(g.loc[o + 1:alvo])
        p = estimar(b, ate=o)
        prev = acumulado(projetar(b, p, np.zeros(h), np.full(h, float(b["ipca"].loc[:o].iloc[-12:].mean())), ate=o))
        e["ponte"].append(real - prev)
        e["passeio"].append(real - acumulado(g.loc[o - 11:o]))
        if focus12 is not None and o in focus12.index:
            e["focus"].append(real - float(focus12[o]))
    rm = lambda v: round(float(np.sqrt(np.mean(np.square(v)))), 2) if v else None  # noqa: E731
    return {"ponte": rm(e["ponte"]), "passeio": rm(e["passeio"]), "focus": rm(e["focus"]), "n": len(e["ponte"]), "n_focus": len(e["focus"])}

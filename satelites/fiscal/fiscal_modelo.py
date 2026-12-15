"""Contas do satélite fiscal: primário estrutural, impulso, trajetória do
primário com as metas da LDO e dívida bruta pela dinâmica de r − g.

Todas as séries são trimestrais (fim do trimestre para fluxos em 12 meses e
estoques; média do trimestre para juros e atividade). Primário em % do PIB,
com + = superávit (o SGS publica a NFSP, com + = déficit).
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import dados as fdados

PASTA = Path(__file__).resolve().parent

SERIES = {
    "nfsp_prim": 5793,   # NFSP primária, setor público consolidado, 12 meses, % do PIB (+ = déficit)
    "nfsp_prim_gc": 5783,  # idem, Governo Federal e Banco Central (governo central)
    "nfsp_nom": 5727,    # NFSP nominal, setor público consolidado, 12 meses, % do PIB
    "dbgg": 13762,       # dívida bruta do governo geral, % do PIB, fim do mês
    "ibc": 24364,        # IBC-Br dessazonalizado, índice
    "selic": 4189,       # Selic efetiva, média do mês, % a.a.
    "ipca": 433,         # IPCA, variação mensal, %
}
"""Séries do SGS usadas pelo satélite (código e conceito)."""

LAMBDA = 0.15
"""Fração da distância até a âncora da LDO que o primário estrutural fecha por
trimestre no cenário central (julgamento; meia-vida de cerca de 4 trimestres)."""

N_TRI = 8
"""Trimestres projetados."""

EXCLUIR = ("2020Q1", "2021Q4")
"""Trimestres fora das estimações e da avaliação (pandemia)."""


def coleta():
    """Baixa as séries do SGS e as expectativas do Focus.

    Returns
    -------
    dict
        ``series`` (dict de pandas.Series mensais, na unidade do SGS),
        ``fontes`` (fonte efetiva de cada série) e ``focus`` (DataFrame das
        medianas anuais do Focus para primário, dívida bruta, Selic, IPCA e
        PIB, última coleta; vazio se o Focus falhar).
    """
    series, fontes = {}, {}
    for nome, cod in SERIES.items():
        series[nome], fontes[nome] = fdados.serie_sgs(cod)
    try:
        f = fdados.olinda("ExpectativasMercadoAnuais",
                          "(Indicador eq 'Resultado primário' or Indicador eq 'Dívida bruta do governo geral' or "
                          "Indicador eq 'Selic' or Indicador eq 'IPCA' or Indicador eq 'PIB Total') and baseCalculo eq 0 "
                          "and Data ge '" + (pd.Timestamp.today() - pd.Timedelta(days=30)).strftime("%Y-%m-%d") + "'",
                          "Indicador,Data,DataReferencia,Mediana")
        f = f[f["Data"] == f["Data"].max()].copy()
        f["DataReferencia"] = f["DataReferencia"].astype(int)
        fontes["focus"] = "BCB Focus (Olinda), " + str(f["Data"].max())
    except Exception as e:  # noqa: BLE001 — o Focus só entra como comparação e premissa do modo independente
        f = pd.DataFrame(columns=["Indicador", "Data", "DataReferencia", "Mediana"])
        fontes["focus"] = f"BCB Focus indisponível ({e})"
    return {"series": series, "fontes": fontes, "focus": f}


def ler_premissas(arquivo=PASTA / "premissas.toml"):
    """Metas e projeções oficiais (LDO) usadas como âncora.

    Parameters
    ----------
    arquivo : pathlib.Path, optional
        Arquivo TOML com a seção ``[ldo]``.

    Returns
    -------
    dict
        ``meta_gc``, ``tolerancia``, ``efetivo_gc``, ``efetivo_regionais`` e
        ``dbgg`` (anos como int, valores em % do PIB), mais ``fonte`` e
        ``data``.
    """
    p = tomllib.loads(Path(arquivo).read_text())["ldo"]
    for k in ("meta_gc", "efetivo_gc", "efetivo_regionais", "dbgg"):
        p[k] = {int(a): float(v) for a, v in p[k].items()}
    return p


def _hp(y, lam=1600.0):
    """Tendência do filtro HP (solução exata, série curta)."""
    n = len(y)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = [1.0, -2.0, 1.0]
    return np.linalg.solve(np.eye(n) + lam * D.T @ D, y)


def trimestral(series):
    """Monta a base trimestral.

    Parameters
    ----------
    series : dict of pandas.Series
        Séries mensais de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral (``PeriodIndex``), com ``p`` (primário do setor
        público consolidado, 12 meses, % do PIB, + = superávit), ``p_gc``
        (governo central), ``juros`` (juros nominais, 12 meses, % do PIB),
        ``d`` (DBGG, % do PIB) — todos no último mês do trimestre —, ``hiato``
        (hiato do IBC-Br pelo filtro HP, %), ``i`` (Selic média, % a.a.), ``pi``
        e ``g`` (IPCA e IBC-Br no trimestre, % a.a.). Só trimestres completos.
    """
    def fim(s):
        s = s.copy()
        s.index = pd.DatetimeIndex(s.index).to_period("M")
        q = s.groupby(s.index.asfreq("Q")).agg(["last", "count"])
        return q["last"].where(q["count"] == 3)

    def media(s):
        s = s.copy()
        s.index = pd.DatetimeIndex(s.index).to_period("M")
        q = s.groupby(s.index.asfreq("Q")).agg(["mean", "count"])
        return q["mean"].where(q["count"] == 3)

    b = pd.DataFrame({
        "p": -fim(series["nfsp_prim"]),
        "p_gc": -fim(series["nfsp_prim_gc"]),
        "juros": fim(series["nfsp_nom"]) - fim(series["nfsp_prim"]),
        "d": fim(series["dbgg"]),
        "i": media(series["selic"]),
    })
    ipca = series["ipca"].copy()
    ipca.index = pd.DatetimeIndex(ipca.index).to_period("M")
    lq = np.log1p(ipca / 100).groupby(ipca.index.asfreq("Q")).agg(["sum", "count"])
    b["pi"] = (np.expm1(4 * lq["sum"]) * 100).where(lq["count"] == 3)
    ibc = media(series["ibc"]).dropna()
    ly = 100 * np.log(ibc)
    b["g"] = (np.expm1(ly.diff() * 4 / 100) * 100)
    b["hiato"] = pd.Series(ly.values - _hp(ly.values), index=ly.index)
    return b.sort_index()


def _amostra(b, cols):
    x = b[cols].dropna()
    return x[(x.index < pd.Period(EXCLUIR[0], "Q")) | (x.index > pd.Period(EXCLUIR[1], "Q"))]


def ciclo(b):
    """Elasticidade do primário ao hiato.

    MQO da variação em 4 trimestres do primário em 12 meses na variação em 4
    trimestres do hiato médio dos últimos 4 trimestres (o fluxo de 12 meses
    reflete a atividade do ano), sem 2020–21.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.

    Returns
    -------
    dict
        ``c`` (p.p. do PIB de primário por 1% de hiato, limitado a [0; 0,6]),
        ``ep`` (erro-padrão), ``n`` e ``r2``.
    """
    x = pd.DataFrame({"dp": b["p"].diff(4), "dh": b["hiato"].rolling(4).mean().diff(4)})
    x = _amostra(x, ["dp", "dh"])
    X = np.column_stack([np.ones(len(x)), x["dh"]])
    beta, *_ = np.linalg.lstsq(X, x["dp"].values, rcond=None)
    res = x["dp"].values - X @ beta
    s2 = res @ res / (len(x) - 2)
    ep = float(np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1]))
    return {"c": float(np.clip(beta[1], 0.0, 0.6)), "c_mqo": float(beta[1]), "ep": ep, "n": len(x),
            "r2": float(1 - res.var() / x["dp"].var())}


def estrutural(b, c):
    """Primário estrutural e impulso fiscal.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    c : float
        Elasticidade de `ciclo`.

    Returns
    -------
    pandas.DataFrame
        ``ciclico`` (c × hiato médio de 4 trimestres), ``estrutural`` e
        ``impulso`` (queda do estrutural em 4 trimestres; + = expansionista),
        em % do PIB.
    """
    h4 = b["hiato"].rolling(4).mean()
    out = pd.DataFrame({"ciclico": c * h4})
    out["estrutural"] = b["p"] - out["ciclico"]
    out["impulso"] = -out["estrutural"].diff(4)
    return out


def ancora(prem, trimestres):
    """Âncora da LDO para o primário do setor público consolidado.

    Resultado efetivo projetado na LDO (governo central mais regionais), que
    já desconta as despesas fora da meta. O valor do ano vale no 4º trimestre
    (o fluxo de 12 meses do 4º trimestre é o do ano); entre um 4º trimestre e
    outro, interpolação linear. Depois do último ano, fica constante.

    Parameters
    ----------
    prem : dict
        Saída de `ler_premissas`.
    trimestres : list of pandas.Period
        Trimestres da projeção.

    Returns
    -------
    numpy.ndarray
        Âncora por trimestre, % do PIB.
    """
    anos = sorted(prem["efetivo_gc"])
    q4 = {a: prem["efetivo_gc"][a] + prem["efetivo_regionais"].get(a, 0.0) for a in anos}
    x = [pd.Period(f"{a}Q4", "Q").ordinal for a in anos]
    return np.array([float(np.interp(q.ordinal, x, [q4[a] for a in anos])) for q in trimestres])


def hiato_futuro(b, n, casa=None, trimestres=None):
    """Hiato projetado: AR(1) do hiato do IBC-Br ou o hiato da casa.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    n : int
        Trimestres.
    casa : dict, optional
        Resultado congelado (modo condicionado), com ``L_GDP_GAP``.
    trimestres : list of pandas.Period, optional
        Trimestres da projeção (para alinhar com a casa).

    Returns
    -------
    numpy.ndarray
        Hiato por trimestre, %.
    """
    if casa is not None and "L_GDP_GAP" in casa.get("projecao", {}):
        tri, v = casa["trimestres_proj"], casa["projecao"]["L_GDP_GAP"]
        return np.array([v[tri.index(str(q))] if str(q) in tri else v[-1] for q in trimestres], float)
    h = _amostra(b, ["hiato"])["hiato"]
    rho = float(np.clip(np.corrcoef(h[1:], h[:-1])[0, 1], 0, 0.95))
    h0 = float(b["hiato"].dropna().iloc[-1])
    return np.array([h0 * rho ** (k + 1) for k in range(n)])


def projetar(b, est, c, prem, hiato_proj, lam=LAMBDA, p0=None):
    """Trajetórias do primário: inércia, central e metas.

    O estrutural parte do último trimestre e anda a fração ``lam`` da
    distância até a âncora da LDO a cada trimestre; o observado soma o
    componente cíclico do hiato projetado.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    est : pandas.DataFrame
        Saída de `estrutural`.
    c : float
        Elasticidade cíclica.
    prem : dict
        Saída de `ler_premissas`.
    hiato_proj : numpy.ndarray
        Hiato projetado (`hiato_futuro`).
    lam : float, default `LAMBDA`
        Velocidade de convergência do cenário central.
    p0 : float, optional
        Primário em 12 meses do último mês publicado, se for posterior ao fim
        do último trimestre completo: o estrutural parte dele (menos o cíclico
        do último trimestre), para não perder os meses do trimestre corrente.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral; colunas ``inercia``, ``central``, ``metas``,
        ``estrutural`` (do central), ``ciclico``, ``ancora`` e ``hiato``, em %
        do PIB (hiato em %).
    """
    q0 = b["p"].dropna().index[-1]
    tri = [q0 + k + 1 for k in range(len(hiato_proj))]
    anc = ancora(prem, tri)
    h_hist = list(b["hiato"].loc[:q0].dropna().iloc[-3:])
    cic = []
    for h in hiato_proj:
        h_hist.append(float(h))
        cic.append(c * np.mean(h_hist[-4:]))
    cic = np.array(cic)
    s0 = float(est["estrutural"].loc[q0]) if p0 is None else float(p0 - est["ciclico"].loc[q0])
    s, sc = s0, []
    for a in anc:
        s = s + lam * (a - s)
        sc.append(s)
    sc = np.array(sc)
    return pd.DataFrame({"inercia": s0 + cic, "central": sc + cic, "metas": anc, "estrutural": sc, "ciclico": cic,
                         "ancora": anc, "hiato": hiato_proj}, index=pd.PeriodIndex(tri, freq="Q"))


def avaliar(b, c, horizontes=range(1, N_TRI + 1), inicio="2012Q1"):
    """Erro fora da amostra da inércia e da inércia com ciclo.

    Em cada origem, a inércia repete o último primário em 12 meses; a variante
    com ciclo repete o estrutural e soma o componente cíclico do hiato
    projetado por AR(1) (estimado só com dados até a origem; o hiato HP usa a
    amostra toda, o que favorece um pouco a variante). Sem alvos em 2020–21.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    c : float
        Elasticidade cíclica.
    horizontes : iterable of int
        Horizontes, em trimestres.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        Por horizonte: ``inercia`` e ``ciclo`` (RMSE, p.p. do PIB) e ``n``.
    """
    p, hz = b["p"].dropna(), b["hiato"]
    h4 = hz.rolling(4).mean()
    erros = {h: {"inercia": [], "ciclo": []} for h in horizontes}
    for o in p.index[p.index >= pd.Period(inicio, "Q")]:
        hh = hz.loc[:o].dropna()
        hh = hh[(hh.index < pd.Period(EXCLUIR[0], "Q")) | (hh.index > pd.Period(EXCLUIR[1], "Q"))]
        rho = float(np.clip(np.corrcoef(hh[1:], hh[:-1])[0, 1], 0, 0.95))
        s0 = float(p.loc[o] - c * h4.loc[o])
        hist = list(hz.loc[:o].iloc[-3:])
        caminho = []
        for k in range(max(horizontes)):
            hist.append(float(hz.loc[o]) * rho ** (k + 1))
            caminho.append(s0 + c * np.mean(hist[-4:]))
        for h in horizontes:
            alvo = o + h
            if alvo not in p.index or pd.Period(EXCLUIR[0], "Q") <= alvo <= pd.Period(EXCLUIR[1], "Q"):
                continue
            erros[h]["inercia"].append(float(p.loc[alvo] - p.loc[o]))
            erros[h]["ciclo"].append(float(p.loc[alvo] - caminho[h - 1]))
    rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None  # noqa: E731
    return {h: {"inercia": rm(e["inercia"]), "ciclo": rm(e["ciclo"]), "n": len(e["inercia"])} for h, e in erros.items()}


def residuo_divida(b, janela=12):
    """Ajuste médio da dívida que a conta de r − g com a Selic não explica.

    Resíduo de :math:`d_t - d_{t-1}\\,(1 + (i_t - \\pi_t - g_t)/400) + p_t/4`, com o
    primário trimestral aproximado por um quarto do de 12 meses. Absorve a
    diferença entre a taxa implícita da dívida e a Selic e os ajustes
    patrimoniais recorrentes.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral`.
    janela : int, default 12
        Trimestres usados na média.

    Returns
    -------
    float
        Ajuste médio, p.p. do PIB por trimestre.
    """
    x = _amostra(b, ["d", "i", "pi", "g", "p"])
    prev = x["d"].shift(1) * (1 + (x["i"] - x["pi"] - x["g"]) / 400) - x["p"] / 4
    r = (x["d"] - prev).dropna()
    return float(r.iloc[-janela:].mean())


def divida(b, prim, i, pi, g, ajuste):
    """Dívida bruta projetada pela dinâmica de r − g.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `trimestral` (ponto de partida: última DBGG).
    prim : array_like
        Primário em 12 meses projetado, % do PIB (+ = superávit).
    i, pi, g : array_like
        Selic, inflação e crescimento real por trimestre, % a.a.
    ajuste : float
        Ajuste por trimestre (`residuo_divida`).

    Returns
    -------
    numpy.ndarray
        DBGG por trimestre, % do PIB.
    """
    d = float(b["d"].dropna().iloc[-1])
    out = []
    for p_, i_, pi_, g_ in zip(prim, i, pi, g):
        d = d * (1 + (i_ - pi_ - g_) / 400) - p_ / 4 + ajuste
        out.append(d)
    return np.array(out)


def premissas_macro(trimestres, focus=None, casa=None, ultimo=None):
    """Selic, inflação e crescimento por trimestre para a conta da dívida.

    Parameters
    ----------
    trimestres : list of pandas.Period
        Trimestres da projeção.
    focus : pandas.DataFrame, optional
        Medianas anuais do Focus (modo independente): Selic de fim de ano,
        IPCA e PIB do ano, constantes dentro do ano.
    casa : dict, optional
        Resultado congelado (modo condicionado): ``RS``, ``D4L_CPI`` e
        ``D4L_GDP``.
    ultimo : dict, optional
        Últimos valores observados (``i``, ``pi``, ``g``, % a.a.), usados nos
        anos sem mediana do Focus anteriores ao primeiro ano com mediana (a
        Selic do ano corrente some do Focus em dezembro).

    Returns
    -------
    tuple of numpy.ndarray
        ``(i, pi, g)``, % a.a.
    """
    if casa is not None:
        tri, pr = casa["trimestres_proj"], casa["projecao"]
        pega = lambda v: np.array([pr[v][tri.index(str(q))] if str(q) in tri else pr[v][-1] for q in trimestres], float)  # noqa: E731
        return pega("RS"), pega("D4L_CPI"), pega("D4L_GDP")

    ultimo = ultimo or {}

    def anual(ind, chave):
        s = focus[focus["Indicador"] == ind].set_index("DataReferencia")["Mediana"].astype(float).sort_index()
        out = []
        for q in trimestres:
            if q.year in s.index:
                out.append(float(s[q.year]))
            elif len(s) and q.year > s.index.max():
                out.append(float(s.iloc[-1]))
            else:
                out.append(float(ultimo.get(chave, s.iloc[0] if len(s) else np.nan)))
        return np.array(out)
    return anual("Selic", "i"), anual("IPCA", "pi"), anual("PIB Total", "g")

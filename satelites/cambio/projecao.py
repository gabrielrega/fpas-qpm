"""Opções de projeção do câmbio: passeio aleatório, a termo, BEER e combinação.

Quatro trajetórias para o câmbio nominal médio do trimestre (R$/US$), todas
a partir do mesmo conjunto de informação (a PTAX do último dia):

* **passeio aleatório**: o último valor da PTAX em todos os trimestres;
* **a termo**: paridade coberta de juros, com a curva prefixada do Tesouro
  Direto (Nelson-Siegel, `satelites.curva.curva_modelo`) e a dos Treasuries;
* **BEER**: câmbio real de equilíbrio pelos fundamentos (termos de troca,
  produtividade relativa, ativos externos líquidos e diferencial de juro real),
  estimado por MQO dinâmico, com um modelo de correção de erros para a volta
  do câmbio real ao equilíbrio e o diferencial de inflação esperada (Focus e
  Fed de Cleveland) para passar ao nominal;
* **combinação**: média simples dos logs das três anteriores.

O câmbio real é o ``L_Z`` da base do QPM (100·log, 2004T1 = 0, + =
depreciação), e o BEER sai na mesma unidade, pronto para sugerir o
``L_Z_BAR`` (ADR 0048). A avaliação é pseudo fora da amostra, com origens
trimestrais desde `INICIO_OOS`, os parâmetros do BEER reestimados a cada
origem e Diebold-Mariano contra o passeio aleatório.

Os fundamentos ficam no último valor nas opções: projetá-los não melhorou o
BEER fora da amostra (ADR 0059). `fundamentos_projetados` serve ao modo
condicionado (`satelites.cambio.condicionado`) e ao teste
`analises.teste_cambio_7a`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import avaliacao as fav
from fpas import dados as fdados
from satelites.curva import curva_modelo as cv

FUNDAMENTOS = {
    "tot": "Termos de troca (100·log, Funcex)",
    "prod": "Produtividade relativa Brasil/EUA (100·log do PIB por ocupado)",
    "nfa": "Ativos externos líquidos (% do PIB)",
    "rdif": "Diferencial de juro real ex ante (p.p.)",
}
"""Fundamentos do BEER e suas unidades (trimestrais)."""

SUAVE = {"prod": 4, "nfa": 4, "rdif": 4}
"""Média móvel (trimestres) aplicada aos fundamentos ruidosos antes do BEER."""

K_DOLS = 1
"""Avanços e defasagens das diferenças no MQO dinâmico."""

H = 8
"""Horizonte das opções, trimestres depois do corrente."""

INICIO = "2004Q1"
"""Início da amostra do BEER (o da base do QPM)."""

INICIO_OOS = "2012Q4"
"""Primeira origem da avaliação fora da amostra: 2004–2012 dá ao BEER uns 30 trimestres para 13 coeficientes."""

HORIZONTES = (1, 2, 4, 8)
"""Horizontes mostrados na avaliação, trimestres."""

OPCOES = {
    "passeio": "passeio aleatório",
    "termo": "a termo",
    "beer": "BEER",
    "comb": "combinação",
}
"""Opções de projeção: chave → rótulo."""

SGS = {"ativo_pii": 24011, "passivo_pii": 24040, "pib_usd": 4385, "ocupados": 24379}
"""SGS: ativo e passivo da posição de investimento internacional (US$ milhões,
trimestral), PIB mensal em US$ milhões e ocupados da PNAD Contínua (mil,
mensal, trimestre móvel)."""

FRED = {"pop_br": "POPTOTBRA647NWDB", "emprego_us": "CE16OV", "pib_us": "GDPC1", "inf_esp_us": "EXPINF1YR",
        "ust_3m": "DGS3MO", "ust_6m": "DGS6MO", "ust_1a": "DGS1", "ust_2a": "DGS2", "ust_3a": "DGS3"}
"""FRED: população do Brasil (anual, Banco Mundial), emprego civil dos EUA
(mil, mensal), PIB real dos EUA (trimestral), inflação esperada em 1 ano
(Fed de Cleveland, %, mensal) e Treasuries de 3 meses a 3 anos (% a.a., diária)."""

IPEA = {"tot": "FUNCEX12_TTR12"}
"""Ipeadata: termos de troca da Funcex (índice, média de 2018 = 100, mensal)."""

PRAZOS_US = {"ust_3m": 0.25, "ust_6m": 0.5, "ust_1a": 1.0, "ust_2a": 2.0, "ust_3a": 3.0}
"""Prazo, em anos, de cada Treasury."""


# --------------------------------------------------------------------- dados
def coleta():
    """Séries das opções de projeção, com cópia local (`fpas.dados`).

    Returns
    -------
    dict
        Uma ``pandas.Series`` por chave de `SGS`, `FRED` e `IPEA`; ``td``
        (tabela do Tesouro Direto, `fpas.dados.tesouro_direto`) e ``fontes``.
    """
    out, fontes = {}, {}
    for k, c in SGS.items():
        out[k], fontes[f"SGS {c}"] = fdados.serie_sgs(c)
    for k, c in FRED.items():
        out[k], fontes[f"FRED {c}"] = fdados.serie_fred(c)
    for k, c in IPEA.items():
        out[k], fontes[f"Ipeadata {c}"] = fdados.serie_ipeadata(c)
    out["td"], fontes["Tesouro Direto"] = fdados.tesouro_direto()
    out["fontes"] = fontes
    return out


def _tri(s, como="mean"):
    """Série mensal ou diária para trimestral (``PeriodIndex``)."""
    s = s.dropna()
    s.index = pd.DatetimeIndex(s.index)
    return getattr(s.resample("QS"), como)().to_period("Q")


def fundamentos(d, base):
    """Painel trimestral do BEER.

    A produtividade é o PIB por ocupado do Brasil relativo ao dos EUA. Antes
    de 2012 (início da PNAD Contínua) os ocupados seguem a população, com a
    razão ocupados/população do primeiro trimestre da PNAD.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.
    base : pandas.DataFrame
        Base do QPM (``vintages/<v>/base.csv``), indexada por trimestre, com
        ``L_Z``, ``L_GDP``, ``PTAX``, ``RS``, ``RS_RW`` e ``E12``.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral desde `INICIO`; colunas ``z`` (100·log do câmbio
        real), ``ls`` (100·log da PTAX média), ``dpi`` (Focus 12 meses menos a
        inflação esperada nos EUA, p.p.) e os `FUNDAMENTOS` (``tot``, ``prod``,
        ``nfa``, ``rdif``) já suavizados por `SUAVE`; ``*_bruto`` sem suavizar.
    """
    b = base.copy()
    b.index = pd.PeriodIndex(b.index.astype(str), freq="Q")
    idx = b.index
    pop = d["pop_br"].copy()
    pop.index = pd.PeriodIndex(pd.DatetimeIndex(pop.index), freq="Q") + 2   # meio do ano
    pop = pop.reindex(pd.period_range(pop.index.min(), idx.max(), freq="Q")).interpolate(limit_direction="forward")
    oc = _tri(d["ocupados"]).reindex(pop.index)
    r0 = (oc / pop).dropna()
    oc = oc.fillna((pop * r0.iloc[0]).where(pop.index < r0.index[0]))
    pib_us = d["pib_us"].copy()
    pib_us.index = pd.PeriodIndex(pd.DatetimeIndex(pib_us.index), freq="Q")
    prod = (b["L_GDP"] - 100 * np.log(oc.reindex(idx))) - 100 * np.log(pib_us / _tri(d["emprego_us"])).reindex(idx)
    q = lambda s: pd.Series(s.values, index=pd.PeriodIndex(pd.DatetimeIndex(s.index), freq="Q"))
    pib_usd = _tri(d["pib_usd"].rolling(12).sum(), "last")   # PIB em 12 meses, US$ milhões
    nfa = 100 * (q(d["ativo_pii"]) - q(d["passivo_pii"])) / pib_usd.reindex(q(d["ativo_pii"]).index)
    inf_us = _tri(d["inf_esp_us"])
    rdif = (b["RS"] - b["E12"]) - (b["RS_RW"] - inf_us.reindex(idx))
    F = pd.DataFrame({"z": b["L_Z"], "ls": 100 * np.log(b["PTAX"]), "dpi": b["E12"] - inf_us.reindex(idx),
                      "tot_bruto": 100 * np.log(_tri(d["tot"])).reindex(idx), "prod_bruto": prod,
                      "nfa_bruto": nfa.reindex(idx), "rdif_bruto": rdif}, index=idx).loc[INICIO:]
    ult = F[["z", "ls"]].dropna().index.max()
    F = F.loc[:ult]
    for c in FUNDAMENTOS:
        x = F[f"{c}_bruto"].ffill()
        F[c] = x.rolling(SUAVE[c], min_periods=1).mean() if c in SUAVE else x
    F["dpi"] = F["dpi"].ffill()
    return F


# ---------------------------------------------------------------------- BEER
def _adf(x):
    """Estatística de Dickey-Fuller aumentado (até 4 defasagens, AIC) de uma série."""
    import warnings

    from statsmodels.tsa.stattools import adfuller

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        return float(adfuller(x.dropna(), maxlag=4, autolag="AIC")[0])


def ajustar_beer(F, ate=None, k=K_DOLS):
    """BEER por MQO dinâmico e correção de erros do câmbio real.

    Equação de longo prazo ``z = c + β'x + Σ_{j=-k..k} γ_j'Δx_{t+j} + u``
    (erros HAC); depois ``Δz_t = a + α·(z − BEER)_{t−1} + φ·Δz_{t−1} + e``.

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `fundamentos`.
    ate : pandas.Period, optional
        Último trimestre usado (para a avaliação fora da amostra).
    k : int, default `K_DOLS`
        Avanços e defasagens.

    Returns
    -------
    dict
        ``beta`` e ``t`` (por fundamento), ``const`` (com os fundamentos
        centrados nas ``medias`` da amostra), ``beer`` (série, 100·log),
        ``alfa`` e ``phi`` (correção de erros), ``t_alfa``, ``meia_vida``
        (trimestres), ``adf`` (estatística do resíduo), ``r2``, ``n`` e ``cov``
        (covariância HAC de constante e β, para a banda).
    """
    cols = list(FUNDAMENTOS)
    d = F.loc[:ate] if ate is not None else F
    med = d[cols].mean()
    X = d[cols] - med          # centrados: a constante não fica quase colinear com os níveis
    dX = X.diff()
    Z = pd.concat([X] + [dX.shift(j).add_suffix(f"_d{j}") for j in range(-k, k + 1)], axis=1)
    dd = pd.concat([d["z"], Z], axis=1).dropna()
    r = sm.OLS(dd["z"], sm.add_constant(dd.drop(columns="z"))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    beer = r.params["const"] + X @ r.params[cols]
    gap = d["z"] - beer
    dz = d["z"].diff()
    e = sm.OLS(dz, sm.add_constant(pd.concat([gap.shift(1).rename("gap"), dz.shift(1).rename("dz1")], axis=1)),
               missing="drop").fit()
    alfa = float(e.params["gap"])
    return {"beta": {c: float(r.params[c]) for c in cols}, "t": {c: float(r.tvalues[c]) for c in cols},
            "const": float(r.params["const"]), "beer": beer, "alfa": alfa, "phi": float(e.params["dz1"]),
            "t_alfa": float(e.tvalues["gap"]), "meia_vida": float(np.log(0.5) / np.log(1 + alfa)) if -1 < alfa < 0 else None,
            "adf": _adf(gap), "r2": float(r.rsquared), "n": int(r.nobs),
            "cov": r.cov_params().loc[["const"] + cols, ["const"] + cols].values, "medias": med}


def trajetoria_beer(aj, z0, beer, dz1, n):
    """Câmbio real projetado pela correção de erros.

    Parameters
    ----------
    aj : dict
        Saída de `ajustar_beer` (usa ``alfa`` e ``phi``).
    z0 : float
        Câmbio real no ponto de partida (100·log).
    beer : float or array_like
        Equilíbrio (100·log): um valor, mantido em todos os trimestres, ou um
        por trimestre, do ponto de partida em diante (o de ``t − 1`` puxa o
        câmbio real de ``t``).
    dz1 : float
        Última variação trimestral do câmbio real.
    n : int
        Trimestres projetados.

    Returns
    -------
    numpy.ndarray
        ``z`` nos `n` trimestres seguintes (100·log).
    """
    z, out = z0, []
    for b in np.broadcast_to(np.asarray(beer, float), (n,)):
        dz = aj["alfa"] * (z - b) + aj["phi"] * dz1
        z, dz1 = z + dz, dz
        out.append(z)
    return np.array(out)


def tendencias(d, o, n_ocup=20, n_prod=40):
    """Crescimento tendencial da ocupação no Brasil e do PIB por ocupado nos EUA.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.
    o : pandas.Period
        Último trimestre usado.
    n_ocup, n_prod : int
        Trimestres na média de cada crescimento.

    Returns
    -------
    tuple of float
        Ocupação (0,3 enquanto a PNAD Contínua não tem `n_ocup` trimestres) e
        PIB por ocupado dos EUA, 100·Δlog por trimestre.
    """
    oc = (100 * np.log(_tri(d["ocupados"]))).loc[:o].dropna()
    us = d["pib_us"].copy()
    us.index = pd.PeriodIndex(pd.DatetimeIndex(us.index), freq="Q")
    us = (100 * np.log(us / _tri(d["emprego_us"]))).loc[:o].dropna()
    g_oc = float(oc.iloc[-1] - oc.iloc[-1 - n_ocup]) / n_ocup if len(oc) > n_ocup else 0.3
    return g_oc, float(us.iloc[-1] - us.iloc[-1 - n_prod]) / n_prod


def fundamentos_projetados(F, o, macro, tc_pib, g_ocup, g_prod_us, quais=("prod", "nfa", "rdif")):
    """Fundamentos do BEER ao longo da projeção.

    Partem do último valor suavizado e somam a variação projetada:

    * **produtividade relativa**: PIB projetado menos a tendência da ocupação
      e a do PIB por ocupado dos EUA (`tendencias`);
    * **ativos externos líquidos**: o estoque dividido pelo crescimento do PIB
      em dólares (PIB real mais inflação dos EUA, câmbio real parado) mais as
      transações correntes, sem ganhos de capital;
    * **diferencial de juro real**: Selic e Fed funds menos a inflação dos 4
      trimestres seguintes, com a média móvel de `SUAVE`;
    * **termos de troca**: parados no último valor (o satélite de commodities
      projeta o IC-Br pelo passeio aleatório).

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `fundamentos`.
    o : pandas.Period
        Último trimestre observado.
    macro : pandas.DataFrame
        Projeção trimestral desde ``o + 1``, em taxa contínua, % a.a.:
        ``RS``, ``PI12`` (IPCA esperado nos 4 trimestres seguintes),
        ``RS_RW``, ``PI12_RW``, ``DLA_GDP`` e ``DLA_CPI_RW``.
    tc_pib : float or array_like
        Transações correntes em 12 meses, % do PIB (um valor ou um por trimestre).
    g_ocup, g_prod_us : float
        Saída de `tendencias`.
    quais : sequence of str
        Fundamentos projetados; os demais ficam no último valor.

    Returns
    -------
    pandas.DataFrame
        `FUNDAMENTOS` de ``o`` em diante (a primeira linha é a observada).
    """
    cols = list(FUNDAMENTOS)
    idx = macro.index
    X = pd.DataFrame([F.loc[o, cols]] * len(idx), index=idx).astype(float)
    if "prod" in quais:
        X["prod"] += np.cumsum(macro["DLA_GDP"].values / 4 - g_ocup - g_prod_us)
    if "nfa" in quais:
        x0 = x = float(F["nfa_bruto"].loc[:o].ffill().iloc[-1])
        g = (macro["DLA_GDP"] + macro["DLA_CPI_RW"]).values / 400
        for q, gi, tc in zip(idx, g, np.broadcast_to(np.asarray(tc_pib, float), (len(idx),))):
            x = x / (1 + gi) + tc / 4
            X.loc[q, "nfa"] += x - x0
    if "rdif" in quais:
        r = (macro["RS"] - macro["PI12"]) - (macro["RS_RW"] - macro["PI12_RW"])
        s = pd.concat([F["rdif_bruto"].loc[:o].ffill(), r])
        X["rdif"] = s.rolling(SUAVE["rdif"], min_periods=1).mean().reindex(idx)
    return pd.concat([F.loc[[o], cols].astype(float), X])


def beer_dos_fundamentos(aj, X):
    """Câmbio real de equilíbrio para um painel de fundamentos.

    Parameters
    ----------
    aj : dict
        Saída de `ajustar_beer`.
    X : pandas.DataFrame
        `FUNDAMENTOS` por trimestre (`fundamentos_projetados`).

    Returns
    -------
    pandas.Series
        BEER, 100·log.
    """
    return aj["const"] + (X[list(aj["beta"])] - aj["medias"]) @ pd.Series(aj["beta"])


# --------------------------------------------------------------------- curvas
def juro_br(fatores, tau):
    """Juro prefixado nos prazos pedidos, pela Nelson-Siegel de um mês.

    Parameters
    ----------
    fatores : pandas.Series
        ``nivel``, ``inclinacao`` e ``curvatura`` (`satelites.curva.curva_modelo.ajustar`).
    tau : array_like
        Prazos, em anos (abaixo de 0,05 ano, usa 0,05).

    Returns
    -------
    numpy.ndarray
        Taxas, % a.a. (base 252).
    """
    return np.asarray(cv.cargas(np.maximum(np.asarray(tau, float), 0.05)) @ fatores[["nivel", "inclinacao", "curvatura"]].values, float)


def juro_us(taxas, tau):
    """Treasuries interpolados linearmente nos prazos pedidos, planos fora dos vértices.

    Parameters
    ----------
    taxas : dict
        Prazo em anos → taxa em % a.a. (vértices com dado).
    tau : array_like
        Prazos, em anos.

    Returns
    -------
    numpy.ndarray
        Taxas, % a.a.
    """
    p = sorted(taxas)
    return np.interp(np.asarray(tau, float), p, [taxas[x] for x in p])


def a_termo(ls0, i_br, i_us, tau):
    """Câmbio a termo pela paridade coberta de juros.

    ``f(τ) = ls0 + 100·τ·[ln(1 + i_br) − ln(1 + i_us)]``.

    Parameters
    ----------
    ls0 : float
        100·log do câmbio à vista, R$/US$.
    i_br, i_us : array_like
        Juros do Brasil e dos EUA nos prazos `tau`, % a.a.
    tau : array_like
        Prazos, em anos.

    Returns
    -------
    numpy.ndarray
        100·log do câmbio a termo.
    """
    tau = np.asarray(tau, float)
    return ls0 + 100 * tau * (np.log1p(np.asarray(i_br) / 100) - np.log1p(np.asarray(i_us) / 100))


# ------------------------------------------------------------------ avaliação
def _ultimo(s, ate):
    """Último valor finito de `s` até a data `ate`."""
    s = s.loc[:ate].dropna()
    return (float(s.iloc[-1]), s.index[-1]) if len(s) else (np.nan, None)


def caminhos(F, aj, o, ls0, data0, fat_br, us, h=H):
    """As quatro opções a partir de uma origem.

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `fundamentos`.
    aj : dict
        Saída de `ajustar_beer` com dados até o trimestre `o`.
    o : pandas.Period
        Último trimestre com dado trimestral (câmbio real e fundamentos).
    ls0 : float
        100·log da PTAX no dia de origem.
    data0 : pandas.Timestamp
        Dia de origem.
    fat_br : pandas.Series
        Fatores de Nelson-Siegel da curva prefixada na origem.
    us : dict
        Treasuries na origem (prazo em anos → % a.a.).
    h : int, default `H`
        Número de trimestres projetados depois do da origem.

    Returns
    -------
    dict
        ``trimestres`` (``PeriodIndex``, do trimestre da origem mais 1 em
        diante), ``tau`` (anos até o meio de cada trimestre), uma série de
        100·log da PTAX média por opção (`OPCOES`) e ``beer``/``z`` (câmbio
        real de equilíbrio e projetado, 100·log).
    """
    q0 = pd.Period(data0, freq="Q")
    qs = pd.period_range(q0 + 1, q0 + h, freq="Q")
    meio = lambda q: q.start_time + (q.end_time - q.start_time) / 2
    tau = np.array([(meio(q) - data0).days / 365.25 for q in qs])
    termo = a_termo(ls0, juro_br(fat_br, tau), juro_us(us, tau), tau)
    beer = float(aj["beer"].loc[o])
    dpi = float(F["dpi"].loc[o])
    tau0 = (data0 - meio(o)).days / 365.25
    z0 = float(F["z"].loc[o]) + (ls0 - float(F["ls"].loc[o])) - dpi * tau0
    dz1 = float(F["z"].diff().loc[o]) if np.isfinite(F["z"].diff().loc[o]) else 0.0
    zq = trajetoria_beer(aj, z0, beer, dz1, h)
    ls_beer = ls0 + (zq - z0) + dpi * tau
    passeio = np.full(h, ls0)
    out = {"trimestres": qs, "tau": tau, "passeio": passeio, "termo": termo, "beer": ls_beer,
           "comb": (passeio + termo + ls_beer) / 3, "beer_nivel": beer, "z": zq, "z0": z0}
    return out


def avaliar(F, d, ptax, inicio=INICIO_OOS, h=H):
    """Avaliação pseudo fora da amostra das quatro opções.

    Em cada fim de trimestre desde `inicio`: reestima o BEER com os dados até
    ali, monta as opções com a PTAX, a curva prefixada (fim do mês) e os
    Treasuries do último dia do trimestre e compara com a PTAX média
    realizada dos trimestres seguintes. Os fundamentos usam as séries de
    hoje (sem vintages), vantagem pequena para o BEER.

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `fundamentos`.
    d : dict
        Saída de `coleta`.
    ptax : pandas.Series
        PTAX diária, R$/US$.
    inicio : str, default `INICIO_OOS`
        Primeira origem.
    h : int, default `H`
        Horizonte máximo.

    Returns
    -------
    dict
        ``erros``: opção → matriz (origens × `h`) de erros em 100·log
        (previsto − realizado, ≈ %); ``origens``; ``tabela``: linhas
        (horizonte, RMSE de cada opção, p de Diebold-Mariano contra o passeio
        para termo, BEER e combinação).
    """
    fat = cv.ajustar(d["td"], ("LTN", "NTN-F"))
    us = {PRAZOS_US[k]: d[k] for k in PRAZOS_US}
    lp = 100 * np.log(ptax.dropna())
    origens = [o for o in pd.period_range(inicio, F.index.max() - 1, freq="Q")]
    E = {k: np.full((len(origens), h), np.nan) for k in OPCOES}
    for i, o in enumerate(origens):
        fim = o.end_time.normalize()
        ls0, d0 = _ultimo(lp, fim)
        m = fat.loc[:o.asfreq("M", "end")]
        if d0 is None or not len(m) or any(np.isnan(_ultimo(us[p], fim)[0]) for p in us):
            continue
        aj = ajustar_beer(F, ate=o)
        c = caminhos(F, aj, o, ls0, d0, m.iloc[-1], {p: _ultimo(us[p], fim)[0] for p in us}, h)
        real = F["ls"].reindex(c["trimestres"]).values
        for k in OPCOES:
            E[k][i] = c[k] - real
    tab = []
    for j in HORIZONTES:
        if j > h:
            continue
        lin = [j] + [fav.metricas(E[k][:, j - 1])["rmse"] for k in OPCOES]
        for k in ("termo", "beer", "comb"):
            dm = fav.diebold_mariano(E[k][:, j - 1], E["passeio"][:, j - 1], j)
            lin.append(None if dm is None else dm["p"])
        tab.append(lin)
    return {"erros": E, "origens": [str(o) for o in origens], "tabela": tab}


# ----------------------------------------------------------------- ao vivo
def opcoes(F, d, ptax):
    """Opções de projeção de hoje e o BEER do último trimestre.

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `fundamentos`.
    d : dict
        Saída de `coleta`.
    ptax : pandas.Series
        PTAX diária, R$/US$.

    Returns
    -------
    dict
        Saída de `caminhos` com a origem no último dia da PTAX, mais ``ajuste``
        (`ajustar_beer` com a amostra toda), ``origem`` (dia), ``curva_br``
        (mês da curva prefixada), ``beer_banda`` (90% do nível de equilíbrio,
        pela covariância HAC) e ``ultimo_tri`` (último trimestre dos
        fundamentos).
    """
    aj = ajustar_beer(F)
    o = F.index.max()
    lp = 100 * np.log(ptax.dropna())
    ls0, d0 = float(lp.iloc[-1]), lp.index[-1]
    fat = cv.ajustar(d["td"], ("LTN", "NTN-F"))
    us = {PRAZOS_US[k]: float(d[k].dropna().iloc[-1]) for k in PRAZOS_US}
    c = caminhos(F, aj, o, ls0, d0, fat.iloc[-1], us)
    x = np.r_[1.0, (F.loc[o, list(FUNDAMENTOS)] - aj["medias"]).values.astype(float)]
    se = float(np.sqrt(x @ aj["cov"] @ x))
    c.update({"ajuste": aj, "origem": d0, "curva_br": str(fat.index[-1]), "ultimo_tri": str(o),
              "beer_banda": (c["beer_nivel"] - 1.645 * se, c["beer_nivel"] + 1.645 * se)})
    return c

"""Modelo do satélite de mercado de trabalho: desemprego, ocupação e massa
salarial nos próximos 12 meses, com o emprego formal do Novo Caged.

Séries mensais (trimestre móvel da PNAD Contínua, rotulado pelo último mês):
taxa de desocupação (%), população ocupada (mil pessoas), rendimento real
habitual (R$) e massa de rendimento real habitual (R$ milhões), mais o
estoque de emprego formal dessazonalizado do Novo Caged. A PNAD é
dessazonalizada por fatores mensais aditivos nas variações (sem 2020–21).

- Desocupação: ``Δu(t) = a + b1·Δu(t−1) + b2·Δu(t−2) + c·g(t)``, com ``g`` o
  crescimento médio de 3 meses do emprego formal (%, Caged), que a projeção
  leva por um AR(1).
- Ocupação: ``Δlog N(t) = a + b·Δlog N(t−1) + c·g(t)``.
- Rendimento real: AR(1) da variação.
- Massa real = ocupação × rendimento.

Avaliação pseudo-fora da amostra desde 2016 (sem alvos em 2020–21) contra o
passeio aleatório e o mesmo modelo sem o Caged. Só dados públicos (BCB SGS).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as D

FONTES = {"desocupacao": 24369, "ocupados": 24379, "rendimento": 24382, "massa": 28545, "caged": 28784}
"""Séries do SGS: desocupação PNAD (%), ocupados (mil), rendimento real habitual (R$),
massa real habitual (R$ milhões) e estoque do Novo Caged dessazonalizado."""

COVID = ("2020-03-01", "2021-12-01")
"""Meses fora da estimação dos fatores sazonais e dos alvos da avaliação."""
H = 12
"""Horizonte da projeção, em meses."""
INICIO_OOS = "2016-01-01"
"""Primeira origem da avaliação pseudo-fora da amostra."""


def coleta():
    """Baixa as séries (com cópia local, `fpas.dados`).

    Returns
    -------
    df : pandas.DataFrame
        Mensal, colunas de `FONTES`, nas unidades do SGS.
    fontes : dict
        Fonte efetiva de cada série.
    """
    out, fontes = {}, {}
    for k, c in FONTES.items():
        out[k], fontes[k] = D.serie_sgs(c, "01/01/2012")
    return pd.DataFrame(out).sort_index(), fontes


def _fora_covid(idx):
    return (idx < pd.Timestamp(COVID[0])) | (idx > pd.Timestamp(COVID[1]))


def dessaz(x: pd.Series, log=False):
    """Dessazonaliza por fatores mensais aditivos nas variações.

    Parameters
    ----------
    x : pandas.Series
        Série mensal (nível).
    log : bool, default False
        Se verdadeiro, trabalha com 100·log (variações em %).

    Returns
    -------
    nivel : pandas.Series
        Série dessazonalizada, na unidade original (exponenciada se `log`).
    fatores : pandas.Series
        Fator sazonal da variação por mês do ano (p.p. ou %), somando zero.
    """
    x = x.dropna()
    y = 100 * np.log(x) if log else x
    d = y.diff()
    ok = d.notna() & _fora_covid(d.index)
    f = d[ok].groupby(d[ok].index.month).mean()
    f = f - f.mean()
    dsa = d - d.index.month.map(f).to_numpy()
    nivel = y.iloc[0] + dsa.fillna(0).cumsum()
    # a diferença para a série original é periódica: centra em zero no último ano
    nivel = nivel - (nivel - y).iloc[-12:].mean()
    return (np.exp(nivel / 100) if log else nivel), f


def preparar(df: pd.DataFrame):
    """Séries dessazonalizadas e variações usadas pelos modelos.

    Parameters
    ----------
    df : pandas.DataFrame
        Saída de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Mensal: ``u`` (desocupação SA, %), ``du`` (p.p.), ``n`` (ocupados SA,
        mil), ``dn`` (%), ``w`` (rendimento real SA, R$), ``dw`` (%), ``m``
        (massa SA, R$ milhões), ``g`` (crescimento médio de 3 meses do
        emprego formal, %).
    """
    p = pd.DataFrame(index=df.index)
    p["u"], _ = dessaz(df["desocupacao"])
    p["n"], _ = dessaz(df["ocupados"], log=True)
    p["w"], _ = dessaz(df["rendimento"], log=True)
    p["m"], _ = dessaz(df["massa"], log=True)
    p["du"] = p["u"].diff()
    p["dn"] = 100 * np.log(p["n"]).diff()
    p["dw"] = 100 * np.log(p["w"]).diff()
    p["g"] = (100 * np.log(df["caged"]).diff()).rolling(3).mean()
    return p


def _ols(y, X):
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return b, float(np.std(y - X @ b, ddof=X.shape[1]))


def estimar(p: pd.DataFrame, ate=None, com_caged=True):
    """Estima as equações até a data `ate` (sem 2020–21).

    Parameters
    ----------
    p : pandas.DataFrame
        Saída de `preparar`.
    ate : pandas.Timestamp, optional
        Último mês da amostra. Padrão: o último com desocupação.
    com_caged : bool, default True
        Inclui o emprego formal (``g``) nas equações.

    Returns
    -------
    dict
        Coeficientes e desvios dos resíduos: ``u`` (const, du−1, du−2, g),
        ``n`` (const, dn−1, g), ``w`` (const, dw−1) e ``g`` (const, g−1).
    """
    q = p.loc[:ate] if ate is not None else p
    q = q[_fora_covid(q.index)]
    out = {}
    d = pd.DataFrame({"y": q["du"], "l1": p["du"].shift(1), "l2": p["du"].shift(2), "g": p["g"]}).loc[q.index].dropna()
    X = np.column_stack([np.ones(len(d)), d["l1"], d["l2"]] + ([d["g"]] if com_caged else []))
    out["u"] = _ols(d["y"].to_numpy(), X)
    d = pd.DataFrame({"y": q["dn"], "l1": p["dn"].shift(1), "g": p["g"]}).loc[q.index].dropna()
    X = np.column_stack([np.ones(len(d)), d["l1"]] + ([d["g"]] if com_caged else []))
    out["n"] = _ols(d["y"].to_numpy(), X)
    d = pd.DataFrame({"y": q["dw"], "l1": p["dw"].shift(1)}).loc[q.index].dropna()
    out["w"] = _ols(d["y"].to_numpy(), np.column_stack([np.ones(len(d)), d["l1"]]))
    gg = p["g"].loc[q.index]
    d = pd.DataFrame({"y": gg, "l1": p["g"].shift(1)}).loc[q.index].dropna()
    out["g"] = _ols(d["y"].to_numpy(), np.column_stack([np.ones(len(d)), d["l1"]]))
    out["com_caged"] = com_caged
    return out


def projetar(p: pd.DataFrame, coef: dict, origem=None, h=H):
    """Projeção mensal a partir de `origem`.

    Parameters
    ----------
    p : pandas.DataFrame
        Saída de `preparar`.
    coef : dict
        Saída de `estimar`.
    origem : pandas.Timestamp, optional
        Último mês observado da PNAD. Padrão: o último disponível.
    h : int, default `H`
        Meses projetados.

    Returns
    -------
    pandas.DataFrame
        ``h`` linhas mensais: ``u`` (%), ``n`` (mil), ``w`` (R$), ``m``
        (R$ milhões) e ``g`` (%), dessazonalizados. O emprego formal usa os
        meses já divulgados do Caged depois de `origem` e o AR(1) no resto.
    """
    origem = origem or p["u"].dropna().index[-1]
    u, n, w, m = (float(p.at[origem, k]) for k in ("u", "n", "w", "m"))
    du1, du2 = float(p.at[origem, "du"]), float(p["du"].shift(1).at[origem])
    dn1, dw1 = float(p.at[origem, "dn"]), float(p.at[origem, "dw"])
    g_obs = p["g"].dropna()
    g = float(g_obs.loc[:origem].iloc[-1])
    bu, bn, bw, bg = coef["u"][0], coef["n"][0], coef["w"][0], coef["g"][0]
    linhas = []
    for k in range(1, h + 1):
        mes = origem + pd.DateOffset(months=k)
        g = float(g_obs[mes]) if mes in g_obs.index else bg[0] + bg[1] * g
        xu = [1, du1, du2] + ([g] if coef["com_caged"] else [])
        du = float(np.dot(bu, xu))
        xn = [1, dn1] + ([g] if coef["com_caged"] else [])
        dn = float(np.dot(bn, xn)); dw = float(bw[0] + bw[1] * dw1)
        u += du; n *= np.exp(dn / 100); w *= np.exp(dw / 100); m *= np.exp((dn + dw) / 100)
        du2, du1, dn1, dw1 = du1, du, dn, dw
        linhas.append({"mes": mes, "u": u, "n": n, "w": w, "m": m, "g": g})
    return pd.DataFrame(linhas).set_index("mes")


def avaliar(p: pd.DataFrame, inicio=INICIO_OOS, horizontes=(1, 3, 6, 12)):
    """Avaliação pseudo-fora da amostra da desocupação.

    Parameters
    ----------
    p : pandas.DataFrame
        Saída de `preparar`.
    inicio : str, default `INICIO_OOS`
        Primeira origem.
    horizontes : tuple of int
        Horizontes avaliados, em meses.

    Returns
    -------
    dict
        ``{h: {"modelo", "sem_caged", "passeio", "n"}}``: RMSE da desocupação
        dessazonalizada, p.p., sem alvos em 2020–21.
    """
    erros = {h: {"modelo": [], "sem_caged": [], "passeio": []} for h in horizontes}
    meses = p["u"].dropna().index
    for o in meses[meses >= pd.Timestamp(inicio)]:
        if o >= meses[-1]:
            break
        c1, c0 = estimar(p, o), estimar(p, o, com_caged=False)
        hmax = max(horizontes)
        pr1 = projetar(p.loc[:o].assign(g=p["g"].loc[:o]), c1, o, hmax)
        pr0 = projetar(p.loc[:o], c0, o, hmax)
        for h in horizontes:
            alvo = o + pd.DateOffset(months=h)
            if alvo not in meses or not _fora_covid(pd.DatetimeIndex([alvo]))[0]:
                continue
            real = float(p.at[alvo, "u"])
            erros[h]["modelo"].append(real - pr1["u"].iloc[h - 1])
            erros[h]["sem_caged"].append(real - pr0["u"].iloc[h - 1])
            erros[h]["passeio"].append(real - float(p.at[o, "u"]))
    rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None
    return {h: {k: rm(v) for k, v in d.items()} | {"n": len(d["modelo"])} for h, d in erros.items()}

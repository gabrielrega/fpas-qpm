"""Fatores de produção: capital e força de trabalho (ADRs 0069, 0073 e 0084).

Usados pelo filtro do QPM (`qpm.dados.montar`) e pela função de produção do
satélite de hiato.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

IPEA_CAPITAL = "DIMAC12_CF_ELC_TOT12"
"""Ipeadata: estoque líquido de capital fixo, total, mensal, R$ constantes."""

DEPRECIACAO = 0.05
"""Depreciação do capital, ao ano."""

CAPITAL_PIB = 2.7
"""Capital inicial (1996T1), em PIBs anuais."""

FBCF_PIB = 0.203
"""Investimento como fração do PIB no ano-base dos índices (1995)."""


def capital(fbcf, pib):
    """Estoque de capital por inventário perpétuo.

    Parameters
    ----------
    fbcf, pib : pandas.Series
        Índices trimestrais dessazonalizados (média de 1995 = 100), desde
        1996T1.

    Returns
    -------
    pandas.Series
        Capital no fim do trimestre, em PIBs anuais de 1995.
    """
    dq = 1 - (1 - DEPRECIACAO) ** 0.25
    k, out = CAPITAL_PIB * float(pib.iloc[0]) / 100, []
    for i in fbcf:
        k = (1 - dq) * k + FBCF_PIB * float(i) / 400
        out.append(k)
    return pd.Series(out, index=fbcf.index)


def estoque_ipea(mensal, inventario):
    """Estoque de capital do Ipea por trimestre, prolongado pelo inventário.

    Parameters
    ----------
    mensal : pandas.Series
        Estoque líquido de capital fixo, total, R$ constantes, mensal.
    inventario : pandas.Series
        Saída de `capital`: dá o crescimento dos trimestres que o Ipea ainda
        não publicou.

    Returns
    -------
    pandas.Series
        Trimestral, na unidade de `mensal`.
    """
    g = mensal.groupby(pd.DatetimeIndex(mensal.index).to_period("Q")).agg(["last", "count"])
    k = g["last"][g["count"] == 3]
    u = k.index[-1]
    dep = inventario.index[inventario.index > u]
    return pd.concat([k, k[u] * inventario[dep] / inventario[u]])


def baixar():
    """Séries brutas dos fatores, com cópia local.

    Returns
    -------
    bruto : dict of pandas.Series
        ``fbcf`` e ``pib`` (índices trimestrais dessazonalizados, 1995 = 100,
        desde 1996), ``ocupados`` (PNAD Contínua, mil pessoas, trimestre móvel)
        e, se disponível, ``estoque`` (Ipea, R$ constantes, mensal).
    fontes : dict
        Fonte efetiva de cada série.
    """
    from fpas import dados as D

    # cópias próprias: as dos outros blocos começam depois de 1996
    b, f = {}, {}
    b["fbcf"], f["FBCF"] = D.com_copia("capital_fbcf", lambda: D.sgs(22113, "01/01/1996"), "BCB SGS 22113")
    b["pib"], f["PIB"] = D.com_copia("capital_pib", lambda: D.sgs(22109, "01/01/1996"), "BCB SGS 22109")
    b["ocupados"], f["Ocupados"] = D.serie_sgs(24379, "01/01/2012")
    try:
        b["estoque"], f["Capital"] = D.serie_ipeadata(IPEA_CAPITAL)
    except Exception as e:  # noqa: BLE001
        f["Capital"] = f"inventário perpétuo da FBCF (Ipeadata indisponível: {e})"
    return b, f


def trimestrais(b):
    """Capital e pessoas ocupadas por trimestre.

    Parameters
    ----------
    b : dict of pandas.Series
        Saída de `baixar`.

    Returns
    -------
    pandas.DataFrame
        ``K`` (estoque do Ipea, `estoque_ipea`; sem ele, saída de `capital`) e
        ``OCUP`` (mil pessoas, dessazonalizados, desde 2012).
    """
    from statsmodels.tsa.seasonal import STL

    q = lambda s: s.set_axis(pd.DatetimeIndex(s.index).to_period("Q"))  # noqa: E731
    o = b["ocupados"]
    g = o.groupby(pd.DatetimeIndex(o.index).to_period("Q")).agg(["last", "count"])
    lo = np.log(g["last"][g["count"] == 3].astype(float))      # o trimestre móvel que fecha no trimestre
    lo = lo - STL(lo.to_numpy(), period=4, robust=True).fit().seasonal
    k = capital(q(b["fbcf"]), q(b["pib"]))
    if "estoque" in b:
        k = estoque_ipea(b["estoque"], k)
    return pd.DataFrame({"K": k, "OCUP": np.exp(lo)})


def observaveis(b, unr):
    """Observáveis do filtro: capital e força de trabalho.

    Parameters
    ----------
    b : dict of pandas.Series
        Saída de `baixar`.
    unr : pandas.Series
        Desocupação dessazonalizada, %, trimestral.

    Returns
    -------
    pandas.DataFrame
        ``DLA_CAP`` (crescimento do capital, 400·Δlog, % a.a.) e ``L_FT``
        (100·log da força de trabalho: ocupados / (1 − u)), desde 2012.
    """
    f = trimestrais(b)
    u = unr.reindex(f.index)
    return pd.DataFrame({"DLA_CAP": 400 * np.log(f["K"]).diff(), "L_FT": 100 * (np.log(f["OCUP"]) - np.log(1 - u / 100))})

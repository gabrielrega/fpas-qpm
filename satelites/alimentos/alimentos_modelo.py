r"""Modelo do satélite de alimentos: alimentação no domicílio e commodities agrícolas em reais.

Trimestral, dessazonalizado:

.. math:: \pi^a_t = c + \rho\,\pi^a_{t-1} + \beta_0\,\Delta ic_t + \beta_1\,\Delta ic_{t-1} + \beta_2\,\Delta ic_{t-2}

com :math:`\Delta ic` a variação anualizada do IC-Br agropecuária em reais.
Depois da origem, o índice fica parado no último mês; o carrego para a média do
trimestre seguinte entra na projeção. O LSPA foi testado como explicativa e
ficou de fora (ADR 0067); a safra de alimentos aparece como contexto.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as D
from satelites import precos_comum as pc

ICBR_AGRO = 27575
"""IC-Br agropecuária em reais, índice mensal (SGS)."""

XS = {"dl_agro": [0, 1, 2]}
"""Explicativas e defasagens."""

MESA = ["arroz", "feijao1", "feijao2", "feijao3", "trigo", "mandioca", "banana", "tomate", "batata1", "batata2", "batata3", "laranja"]
"""Lavouras do LSPA que vão à mesa (`satelites.safra.safra_modelo.LAVOURAS`)."""


def coleta():
    """Grupos do IPCA e IC-Br agropecuária, com cópia local.

    Returns
    -------
    dict
        ``grupos`` (variação mensal, %), ``agro`` (índice mensal) e ``fontes``.
    """
    g, f = {}, {}
    for k, c in pc.GRUPOS.items():
        g[k], f[f"IPCA {pc.ROTULOS[k].lower()}"] = D.serie_sgs(c, "01/01/2004")
    a, f["IC-Br agropecuária"] = D.serie_sgs(ICBR_AGRO, "01/01/2004")
    return {"grupos": g, "agro": a, "fontes": f}


def trimestral(d):
    """Base trimestral da equação.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.

    Returns
    -------
    pandas.DataFrame
        ``alim`` e ``dl_agro``, % a.a.
    """
    from blocos.inflacao_grupos import trimestral as grupos
    q = grupos({"alim": d["grupos"]["alim"]})
    q["dl_agro"] = 400 * np.log(pc.media_trimestral(d["agro"])).diff()
    return q


def prever(q, agro, o):
    """Projeção de `satelites.precos_comum.H` trimestres a partir de uma origem.

    Parameters
    ----------
    q : pandas.DataFrame
        Saída de `trimestral`.
    agro : pandas.Series
        IC-Br agropecuária em reais, mensal.
    o : pandas.Period
        Origem.

    Returns
    -------
    previsao : numpy.ndarray
        % a.a.
    coef : dict
        Coeficientes.
    """
    return pc.prever_adl(q, "alim", XS, o, {"dl_agro": pc.carrego(agro, o)})


def safra_de_mesa(L, P):
    """Variação da produção das lavouras de mesa na última estimativa do LSPA.

    Parameters
    ----------
    L, P : pandas.DataFrame
        LSPA e valor da produção (`satelites.safra.safra_modelo`).

    Returns
    -------
    mes : str
        Mês da estimativa.
    total : float
        Variação ponderada pelo valor, % sobre o ano anterior.
    lavouras : pandas.Series
        Variação por lavoura, %.
    """
    from satelites.safra import safra_modelo as sm
    per = L.index.max()
    fim = sm.final(L)
    w = sm.pesos(per.year, P, fim)[MESA]
    r = (L.loc[per] / fim.loc[per.year - 1])[MESA]
    ok = w.notna() & r.notna()
    return str(per), float(100 * ((w[ok] * r[ok]).sum() / w[ok].sum() - 1)), 100 * (r[ok] - 1)

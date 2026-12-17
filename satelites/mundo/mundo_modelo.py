"""Modelo do satélite de economia global além dos EUA.

Premissas oficiais e dados recentes de China e área do euro:

* **FMI (World Economic Outlook, API do DataMapper):** crescimento do PIB
  real e inflação média de China, área do euro, mundo e, para comparar,
  EUA, no ano corrente e nos dois seguintes;
* **FRED:** PIB real da área do euro (trimestral), inflação ao consumidor
  harmonizada (HICP, mensal) e taxa de depósito do BCE (diária).

Não há modelo próprio: são premissas oficiais (ADR 0053).
"""
from __future__ import annotations

import json

import pandas as pd

from fpas import dados as fdados

URL_FMI = "https://www.imf.org/external/datamapper/api/v1/{ind}/{paises}"
"""API do DataMapper do FMI."""

PAISES = {"CHN": "China", "EURO": "Área do euro", "WEOWORLD": "Mundo", "USA": "EUA"}
"""Códigos do DataMapper → nomes."""

INDICADORES = {"NGDP_RPCH": "PIB real (%)", "PCPIPCH": "Inflação média (%)"}
"""Indicadores do WEO."""

FRED = {"pib_ea": "CLVMNACSCAB1GQEA19", "hicp_ea": "CP0000EZ19M086NEST", "deposito_bce": "ECBDFR"}
"""FRED: PIB real da área do euro (milhões de euros encadeados, trimestral, com
ajuste), HICP (índice 2015 = 100, mensal) e taxa de depósito do BCE (% a.a.,
diária)."""


def fmi(ind):
    """Valores anuais de um indicador do WEO para `PAISES`.

    Parameters
    ----------
    ind : str
        Código do indicador (`INDICADORES`).

    Returns
    -------
    pandas.DataFrame
        Índice anual (``int``), uma coluna por código de `PAISES`, %.
    """
    d = json.loads(fdados.baixar(URL_FMI.format(ind=ind, paises="/".join(PAISES)), timeout=120, navegador=True))
    v = d["values"][ind]
    return pd.DataFrame({p: pd.Series({int(a): float(x) for a, x in v.get(p, {}).items()}) for p in PAISES}).sort_index()


def coleta():
    """Premissas do FMI e séries do FRED, com cópia local.

    Returns
    -------
    dict
        ``fmi`` (indicador → DataFrame de `fmi`), ``series`` (chave de
        `FRED` → Series) e ``fontes``.
    """
    fontes, out = {}, {}
    for ind in INDICADORES:
        arq = fdados.CACHE / f"fmi_{ind}.csv"
        try:
            out[ind] = fmi(ind)
            fdados.CACHE.mkdir(parents=True, exist_ok=True)
            out[ind].to_csv(arq, index_label="ano")
            fontes[f"FMI {ind}"] = "FMI, World Economic Outlook (DataMapper)"
        except Exception as e:  # noqa: BLE001
            if not arq.exists():
                raise
            out[ind] = pd.read_csv(arq, index_col="ano")
            fontes[f"FMI {ind}"] = f"FMI, cópia local (download falhou: {e})"
    s = {}
    for k, c in FRED.items():
        s[k], fontes[f"FRED {c}"] = fdados.serie_fred(c)
    return {"fmi": out, "series": s, "fontes": fontes}


def recentes(series):
    """Indicadores recentes da área do euro.

    Parameters
    ----------
    series : dict
        ``series`` de `coleta`.

    Returns
    -------
    dict
        ``pib`` (último trimestre, variação sobre o anterior anualizada e
        sobre o mesmo trimestre do ano anterior, %), ``hicp`` (último mês e
        variação em 12 meses, %) e ``deposito`` (última data e taxa, %).
    """
    p = series["pib_ea"].dropna()
    h = series["hicp_ea"].dropna()
    d = series["deposito_bce"].dropna()
    return {"pib": {"periodo": f"{pd.Timestamp(p.index[-1]).to_period('Q')}", "tri_anualizado": float(100 * ((p.iloc[-1] / p.iloc[-2]) ** 4 - 1)),
                    "anual": float(100 * (p.iloc[-1] / p.iloc[-5] - 1))},
            "hicp": {"periodo": f"{pd.Timestamp(h.index[-1]):%Y-%m}", "doze_meses": float(100 * (h.iloc[-1] / h.iloc[-13] - 1))},
            "deposito": {"data": f"{pd.Timestamp(d.index[-1]):%Y-%m-%d}", "taxa": float(d.iloc[-1])}}

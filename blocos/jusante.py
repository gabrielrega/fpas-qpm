"""Roda os blocos a jusante sobre uma projeção (base ou casa).

Reúne os insumos que dependem de dados (baixados na rodada automática e
gravados na vintage) e as contas sobre a projeção, para que o congelamento
refaça as mesmas contas sobre a projeção da casa sem rede.
"""
from __future__ import annotations

from . import pib_nominal, trabalho


def insumos(base, trimestres_hist, hiato_hist):
    """Insumos dos blocos a jusante para a vintage.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral da rodada (usa a coluna ``UNR``, desocupação
        dessazonalizada, %).
    trimestres_hist : list of str
        Trimestres do histórico.
    hiato_hist : list of float
        Hiato do produto filtrado, %, alinhado.

    Returns
    -------
    dict
        ``pib_nominal`` (`pib_nominal.insumos`) e ``trabalho``
        (`trabalho.insumos`), cada um só se os dados existirem; ``avisos``
        com o que faltou.
    """
    out, avisos = {}, []
    try:
        out["pib_nominal"] = pib_nominal.insumos()
    except Exception as e:  # noqa: BLE001 - bloco a jusante não derruba a rodada
        avisos.append(f"PIB nominal: {e}")
    if "UNR" in base and base["UNR"].notna().any():
        out["trabalho"] = trabalho.insumos(trimestres_hist, base["UNR"].tolist(), hiato_hist)
    else:
        avisos.append("trabalho: sem série de desemprego")
    out["avisos"] = avisos
    return out


def calcular(ins, trimestres_hist, trimestres_proj, hist, proj, anual):
    """Blocos a jusante sobre uma projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos` (gravada na vintage em ``jusante_insumos``).
    trimestres_hist, trimestres_proj : list of str
        Trimestres do histórico e da projeção.
    hist, proj : dict of list
        Séries exibidas do histórico e da projeção (usa ``DLA_CPI`` e
        ``L_GDP_GAP``).
    anual : list of dict
        Tabela anual da projeção (`rodada.tabela_anual`).

    Returns
    -------
    dict
        ``pib_nominal`` (lista anual) e ``trabalho`` (trimestral e anual),
        para os blocos com insumos.
    """
    out = {}
    if ins.get("pib_nominal"):
        out["pib_nominal"] = pib_nominal.projetar(ins["pib_nominal"], trimestres_hist + trimestres_proj,
                                                  {"DLA_CPI": hist["DLA_CPI"] + proj["DLA_CPI"]}, anual)
    if ins.get("trabalho"):
        out["trabalho"] = trabalho.projetar(ins["trabalho"], trimestres_proj, proj["L_GDP_GAP"])
    return out

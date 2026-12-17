"""Roda os blocos a jusante sobre uma projeção (base ou casa).

Reúne os insumos que dependem de dados (baixados na rodada automática e
gravados na vintage) e as contas sobre a projeção, para que o congelamento
refaça as mesmas contas sobre a projeção da casa sem rede.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import contas_externas, contas_fiscais, demanda_oferta, energia, inflacao_grupos, juros_mercado, pib_nominal, trabalho

SATELITE_TRABALHO = Path(__file__).resolve().parent.parent / "satelites" / "trabalho" / "saida" / "ultima.json"
"""Última edição do satélite de mercado de trabalho, usada no começo da projeção do desemprego."""


def ler_satelite_trabalho(caminho=SATELITE_TRABALHO):
    """Desocupação trimestral da última edição do satélite de trabalho.

    Parameters
    ----------
    caminho : pathlib.Path, default `SATELITE_TRABALHO`
        Arquivo da edição.

    Returns
    -------
    dict or None
        ``{"edicao": "2026-10", "trimestral": {"2026Q4": 5.42, ...}}``
        (desocupação dessazonalizada, %), ou ``None`` sem edição.
    """
    p = Path(caminho)
    if not p.exists():
        return None
    ed = json.loads(p.read_text())
    tri = (ed.get("dados") or {}).get("trimestral")
    return {"edicao": ed.get("edicao"), "trimestral": tri} if tri else None


def insumos(base, trimestres_hist, hiato_hist, satelite=None, hist=None):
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
    satelite : dict, optional
        Saída de `ler_satelite_trabalho`, para o começo da projeção do
        desemprego.
    hist : dict of list, optional
        Histórico do QPM na unidade exibida (``D4L_GDP``, ``L_Z_GAP``,
        ``L_GDP_RW_GAP``), para estimar o bloco de demanda e oferta.

    Returns
    -------
    dict
        ``pib_nominal`` (`pib_nominal.insumos`), ``trabalho``
        (`trabalho.insumos`), ``inflacao_grupos`` (`inflacao_grupos.insumos`)
        ``demanda_oferta`` (`demanda_oferta.insumos`), ``contas_fiscais``
        (`contas_fiscais.insumos`), ``juros_mercado`` (prêmio de prazo da
        última edição do satélite de curva) e ``contas_externas`` (ponto de
        partida da última edição do satélite de contas externas) e ``energia``
        (`energia.insumos`), cada um só
        se os dados existirem;
        ``avisos`` com o que faltou.
    """
    out, avisos = {}, []
    try:
        out["pib_nominal"] = pib_nominal.insumos()
    except Exception as e:  # noqa: BLE001 - bloco a jusante não derruba a rodada
        avisos.append(f"PIB nominal: {e}")
    if "UNR" in base and base["UNR"].notna().any():
        out["trabalho"] = trabalho.insumos(trimestres_hist, base["UNR"].tolist(), hiato_hist,
                                           satelite=(satelite or {}).get("trimestral"))
        if satelite and out["trabalho"]["satelite"]:
            out["trabalho"]["satelite_edicao"] = satelite["edicao"]
    else:
        avisos.append("trabalho: sem série de desemprego")
    try:
        out["inflacao_grupos"] = inflacao_grupos.insumos(inflacao_grupos.baixar())
    except Exception as e:  # noqa: BLE001
        avisos.append(f"inflação por grupo: {e}")
    if hist is not None:
        try:
            out["demanda_oferta"] = demanda_oferta.insumos(demanda_oferta.baixar(), trimestres_hist, hist,
                                                           safra=demanda_oferta.ler_safra())
        except Exception as e:  # noqa: BLE001
            avisos.append(f"demanda e oferta: {e}")
    try:
        out["contas_fiscais"] = contas_fiscais.insumos()
    except Exception as e:  # noqa: BLE001
        avisos.append(f"contas fiscais: {e}")
    jm = juros_mercado.insumos()
    if jm:
        out["juros_mercado"] = jm
    else:
        avisos.append("juros de mercado: sem edição do satélite de curva")
    ce = contas_externas.insumos()
    if ce:
        out["contas_externas"] = ce
    else:
        avisos.append("contas externas: sem edição do satélite de contas externas")
    try:
        en = energia.insumos(base)
        if en:
            out["energia"] = en
        else:
            avisos.append("energia: sem as séries de vendas de combustíveis e carga")
    except Exception as e:  # noqa: BLE001
        avisos.append(f"energia: {e}")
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
        Séries exibidas do histórico e da projeção (usa ``DLA_CPI``,
        ``DLA_CPIX``, ``DLA_CPIN``, ``L_GDP_GAP``, ``D4L_GDP``, ``L_Z_GAP`` e
        ``L_GDP_RW_GAP``; ``PRIM_T``, ``DIV`` e ``RS`` para as contas
        fiscais).
    anual : list of dict
        Tabela anual da projeção (`rodada.tabela_anual`).

    Returns
    -------
    dict
        ``pib_nominal`` (lista anual), ``trabalho``, ``inflacao_grupos`` e
        ``demanda_oferta``, ``contas_fiscais`` (trimestral e anual),
        ``juros_mercado``, ``contas_externas`` e ``energia`` (anual), para os
        blocos com insumos.
    """
    out = {}
    if ins.get("pib_nominal"):
        out["pib_nominal"] = pib_nominal.projetar(ins["pib_nominal"], trimestres_hist + trimestres_proj,
                                                  {"DLA_CPI": hist["DLA_CPI"] + proj["DLA_CPI"]}, anual)
    if ins.get("trabalho"):
        out["trabalho"] = trabalho.projetar(ins["trabalho"], trimestres_proj, proj["L_GDP_GAP"])
    if ins.get("inflacao_grupos"):
        out["inflacao_grupos"] = inflacao_grupos.projetar(ins["inflacao_grupos"], trimestres_proj, proj)
    if ins.get("demanda_oferta"):
        out["demanda_oferta"] = demanda_oferta.projetar(ins["demanda_oferta"], trimestres_hist, trimestres_proj, hist, proj)
    if ins.get("contas_fiscais"):
        cf = contas_fiscais.projetar(ins["contas_fiscais"], trimestres_hist, trimestres_proj, hist, proj, out.get("pib_nominal"))
        if cf:
            out["contas_fiscais"] = cf
    if ins.get("juros_mercado"):
        jm = juros_mercado.projetar(ins["juros_mercado"], trimestres_proj, proj)
        if jm:
            out["juros_mercado"] = jm
    if ins.get("contas_externas"):
        ce = contas_externas.projetar(ins["contas_externas"], trimestres_proj, proj)
        if ce:
            out["contas_externas"] = ce
    if ins.get("energia"):
        out["energia"] = energia.projetar(ins["energia"], anual)
    return out

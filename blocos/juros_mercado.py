"""Bloco a jusante de juros de mercado: taxas prefixadas coerentes com a
trajetória de Selic da projeção e com o prêmio de prazo medido pelo satélite
de curva (ADR 0040).

:math:`i_t(h) = \\bar{\\imath}_{t,h} + \\pi^{prazo}_t(h)`: a Selic média da
projeção nos próximos ``h`` anos mais o prêmio de prazo, que parte do último
medido e volta à média histórica. Não volta para a projeção.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SATELITE_CURVA = Path(__file__).resolve().parent.parent / "satelites" / "curva" / "saida" / "ultima.json"
"""Última edição do satélite de curva."""

RHO = 0.8
"""Persistência trimestral do desvio do prêmio de prazo em relação à média
histórica (meia-vida de cerca de 3 trimestres; julgamento: o prêmio não
previu as taxas fora da amostra, ADR 0039)."""

PRAZOS = (1, 2, 5)
"""Prazos projetados, em anos."""


def insumos(caminho=SATELITE_CURVA):
    """Prêmio de prazo atual e médio da última edição do satélite de curva.

    Parameters
    ----------
    caminho : pathlib.Path, default `SATELITE_CURVA`
        Arquivo da edição.

    Returns
    -------
    dict or None
        ``edicao``, ``mes``, ``premio`` e ``premio_medio`` (por prazo,
        ``"1a"``..., p.p.) e ``taxas_pre`` (% a.a.); ``None`` sem edição.
    """
    p = Path(caminho)
    if not p.exists():
        return None
    ed = json.loads(p.read_text())
    d = ed.get("dados") or {}
    if "premio" not in d:
        return None
    return {"edicao": ed.get("edicao"), "mes": d.get("mes"), "premio": d["premio"], "premio_medio": d["premio_medio"],
            "taxas_pre": d.get("taxas_pre", {})}


def projetar(ins, trimestres_proj, proj, rho=RHO):
    """Taxas prefixadas no fim de cada ano da projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_proj : list of str
        Trimestres da projeção.
    proj : dict of list
        Séries exibidas da projeção (usa ``RS``, Selic média do trimestre, %
        a.a.).
    rho : float, default `RHO`
        Persistência trimestral do desvio do prêmio.

    Returns
    -------
    dict
        ``anual``: para cada 4º trimestre, ``pre_1a``, ``pre_2a`` e
        ``pre_5a`` (% a.a.); ``{}`` sem insumos ou sem ``RS``.
    """
    if not ins or "RS" not in proj:
        return {}
    rs = np.array(proj["RS"], float)
    anual = []
    for k, q in enumerate(trimestres_proj):
        if not q.endswith("Q4"):
            continue
        linha = {"ano": int(q[:4])}
        for p in PRAZOS:
            c = f"{p}a"
            n = 4 * p
            futuro = np.concatenate([rs[k + 1:k + 1 + n], np.full(max(0, n - len(rs[k + 1:k + 1 + n])), rs[-1])])
            prem = ins["premio_medio"][c] + (ins["premio"][c] - ins["premio_medio"][c]) * rho ** (k + 1)
            linha[f"pre_{c}"] = round(float(futuro.mean() + prem), 2)
        anual.append(linha)
    return {"anual": anual}

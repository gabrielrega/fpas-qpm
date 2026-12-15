"""Ponte do satélite de IPCA para o QPM: sugestões de tune trimestrais.

Traduz a projeção mensal em IPCA cheio (``DLA_CPI``) e núcleo (``DLA_CPIX``)
tri anualizados e dessazonalizados, nas definições das séries que o QPM
observa, para os trimestres com algum mês projetado.
"""
from __future__ import annotations

import numpy as np

from fpas.satelite import sugestao

Z90 = 1.645


def desvio_trimestral(rmse_mensal, meses_projetados, h0):
    """Desvio-padrão aproximado do IPCA tri anualizado de um trimestre.

    Soma as variâncias dos erros mensais dos meses projetados do trimestre
    (supondo erros independentes) e anualiza (taxa trimestral × 4).

    Parameters
    ----------
    rmse_mensal : dict
        RMSE ex-COVID do bottom-up por horizonte (``{"1": 0.28, "3": 0.31,
        ...}``), p.p. por mês.
    meses_projetados : int
        Meses projetados no trimestre (0 a 3).
    h0 : int
        Horizonte do primeiro mês projetado do trimestre.

    Returns
    -------
    float or None
        Desvio-padrão, p.p. a.a.; ``None`` se não houver mês projetado.
    """
    if meses_projetados <= 0 or not rmse_mensal:
        return None
    hs = sorted(int(h) for h in rmse_mensal)
    rs = [rmse_mensal[str(h)] for h in hs]
    var = sum(np.interp(h, hs, rs) ** 2 for h in range(h0, h0 + meses_projetados))
    return float(4 * np.sqrt(var))


def sugestoes(trimestres, origem, rmse_mensal, modo="independente"):
    """Sugestões de tune do QPM a partir dos trimestres do satélite.

    Parameters
    ----------
    trimestres : list of dict
        Saída de `satelites.ipca.rodar.trimestralizar` (``DLA_CPI``,
        ``DLA_CPIX``, meses e meses projetados), % a.a.
    origem : str
        Último mês com IPCA divulgado (``"2026-11"``).
    rmse_mensal : dict
        RMSE ex-COVID do bottom-up por horizonte, p.p. por mês.
    modo : str, default "independente"
        Modo da edição, registrado na fonte.

    Returns
    -------
    list of dict
        Sugestões (`fpas.satelite.sugestao`); o IPCA cheio leva banda de 90%.
    """
    out, h = [], 1
    for l in trimestres:
        proj = l["meses_projetados"]
        divulgado = proj == 0
        fonte = "IPCA divulgado" if divulgado else (
            f"satélite IPCA bottom-up, origem {origem}" + (" (condicionado à casa)" if modo == "condicionado" else ""))
        sd = desvio_trimestral(rmse_mensal, proj, h) if not divulgado else None
        banda = (l["DLA_CPI"] - Z90 * sd, l["DLA_CPI"] + Z90 * sd) if sd else None
        out.append(sugestao("DLA_CPI", l["trimestre"], l["DLA_CPI"], fonte, l["meses"], banda))
        out.append(sugestao("DLA_CPIX", l["trimestre"], l["DLA_CPIX"], fonte, l["meses"]))
        h += proj
    return out

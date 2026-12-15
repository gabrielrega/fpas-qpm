"""Ponte do nowcast do PIB para o QPM: PIB tri anualizado do trimestre-alvo."""
from __future__ import annotations

from fpas.satelite import sugestao


def anualizar(qoq):
    """Variação trimestral para taxa anualizada.

    Parameters
    ----------
    qoq : float
        Variação contra o trimestre anterior, %.

    Returns
    -------
    float
        Taxa anualizada, % a.a.
    """
    return ((1 + qoq / 100) ** 4 - 1) * 100


def sugestoes(R, trimestre):
    """Sugestão de tune do PIB (``DLA_GDP``) a partir do nowcast.

    Parameters
    ----------
    R : dict
        ``resultados.json`` da pipeline (`satelites.pib.pib_modelo.main`).
    trimestre : str
        Trimestre-alvo no formato do QPM (``"2026Q4"``).

    Returns
    -------
    list of dict
        Uma sugestão, com a banda de 90% do modelo preferido anualizada.
    """
    pref = R["modelo_preferido"]
    n = R["nowcast"][pref]
    meses = ", ".join(f"{k.upper()} {v}/3" for k, v in R["meses_disp"].items())
    return [sugestao("DLA_GDP", trimestre, anualizar(n["pib_qoq"]), f"satélite PIB ({pref}), {R['alvo']}",
                     f"QoQ {n['pib_qoq']:+.2f}%; {meses}", (anualizar(n["ic90_lo"]), anualizar(n["ic90_hi"])))]

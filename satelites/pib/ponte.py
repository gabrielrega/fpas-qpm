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


def sugestao_t1(t1, modelo):
    """Sugestão de tune do PIB (``DLA_GDP``) para o trimestre seguinte ao alvo.

    Parameters
    ----------
    t1 : dict
        Saída de `satelites.pib.variante.t_mais_1`.
    modelo : str
        Modelo do nowcast que alimenta o AR(1).

    Returns
    -------
    list of dict
        Uma sugestão, com a banda de 90% anualizada.
    """
    return [sugestao("DLA_GDP", _tri_qpm(t1["trimestre"]), anualizar(t1["pib_qoq"]), f"satélite PIB, t+1 (AR(1) sobre o nowcast {modelo})",
                     f"QoQ {t1['pib_qoq']:+.2f}%; RMSE {t1['rmse']:.2f}", (anualizar(t1["ic90_lo"]), anualizar(t1["ic90_hi"])))]


def _tri_qpm(rotulo):
    return rotulo.replace("T", "Q")

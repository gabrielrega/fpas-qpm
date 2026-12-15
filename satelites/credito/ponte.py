"""Ponte do satélite de crédito para o QPM: spread médio (``SPR``)."""
from __future__ import annotations

from fpas.satelite import sugestao


def sugestoes(spread, rmse, origem, modo):
    """Sugestões de tune do spread médio do crédito.

    Parameters
    ----------
    spread : pandas.Series
        Spread projetado por trimestre, p.p. (`credito_modelo.projetar_spread`).
    rmse : dict
        RMSE fora da amostra por horizonte (`credito_modelo.avaliar_spread`).
    origem : str
        Último dado usado (``"10/2026"``).
    modo : str
        Modo da edição.

    Returns
    -------
    list of dict
        Uma sugestão por trimestre, com banda de 90% (± 1,645 × RMSE).
    """
    out = []
    for k, (q, v) in enumerate(spread.items(), start=1):
        e = (rmse.get(k) or {}).get("modelo") or 0.0
        out.append(sugestao("SPR", str(q), float(v), f"satélite de crédito, dados até {origem}" + (" (Selic da casa)" if modo == "condicionado" else " (Selic do Focus)"),
                            "repasse da Selic ao spread", (float(v - 1.645 * e), float(v + 1.645 * e))))
    return out

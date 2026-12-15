"""Ponte do satélite fiscal para o QPM: primário em 12 meses (``PRIM_T``)."""
from __future__ import annotations

from fpas.satelite import sugestao


def sugestoes(proj, rmse, origem, modo):
    """Sugestões de tune do primário observado.

    Parameters
    ----------
    proj : pandas.DataFrame
        Projeção trimestral (`fiscal_modelo.projetar`), com ``central``, % do PIB.
    rmse : dict
        RMSE da inércia por horizonte (`fiscal_modelo.avaliar`), p.p. do PIB.
    origem : str
        Último dado usado (``"10/2026"``).
    modo : str
        Modo da edição.

    Returns
    -------
    list of dict
        Uma sugestão por trimestre, com banda de 90% (± 1,645 × RMSE da inércia
        no horizonte).
    """
    out = []
    for k, (q, v) in enumerate(proj["central"].items(), start=1):
        e = (rmse.get(k) or {}).get("inercia") or 0.0
        out.append(sugestao("PRIM_T", str(q), float(v), f"satélite fiscal, dados até {origem}" + (" (condicionado à casa)" if modo == "condicionado" else ""),
                            "convergência parcial à LDO", (float(v - 1.645 * e), float(v + 1.645 * e))))
    return out

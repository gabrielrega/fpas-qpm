"""Ponte do satélite Copom para o QPM: Selic efetiva média por trimestre."""
from __future__ import annotations

import numpy as np

from fpas.satelite import sugestao


def sugestoes(trimestres, medias, origem, modo):
    """Sugestões de tune da Selic (``RS``).

    Parameters
    ----------
    trimestres : list of str
        Trimestres do QPM (``"2027Q1"``).
    medias : numpy.ndarray
        sims × len(trimestres), Selic efetiva média simulada, % a.a.
    origem : str
        Última reunião usada (``"R8/2026"``).
    modo : str
        Modo da edição.

    Returns
    -------
    list of dict
        Uma sugestão por trimestre: a média das trajetórias, com a banda de
        90% (percentis 5 e 95). Um trimestre sem reunião futura tem banda
        nula: a Selic dele já está decidida.
    """
    out = []
    for j, q in enumerate(trimestres):
        v = medias[:, j]
        lo, hi = np.percentile(v, [5, 95])
        det = "decidida" if hi - lo < 1e-6 else f"média de {len(v)} trajetórias"
        out.append(sugestao("RS", q, float(v.mean()), f"satélite Copom, após {origem}" + (" (condicionado à casa)" if modo == "condicionado" else ""),
                            det, (float(lo), float(hi))))
    return out

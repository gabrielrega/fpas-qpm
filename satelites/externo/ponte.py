"""Ponte do satélite de premissas externas para o QPM: bloco dos EUA."""
from __future__ import annotations

from fpas.satelite import sugestao

ROTULOS = {"RS_RW": "Fed funds", "DLA_CPI_RW": "CPI", "L_GDP_RW_GAP": "hiato"}


def sugestoes(linhas, sep_data=None):
    """Sugestões de tune do bloco externo, trimestre a trimestre.

    Parameters
    ----------
    linhas : list of dict
        Saída de `satelites.externo.rodar.trajetorias` (``RS_RW`` em % a.a.,
        ``DLA_CPI_RW`` em % a.a. tri anualizado, ``L_GDP_RW_GAP`` em %).
    sep_data : str, optional
        Data da última atualização das medianas do FOMC.

    Returns
    -------
    list of dict
        Uma sugestão por variável e trimestre com valor (sem banda: premissa).
    """
    fonte = f"premissas EUA (FOMC{' ' + sep_data if sep_data else ''}, CBO)"
    return [sugestao(v, l["trimestre"], l[v], fonte, ROTULOS[v])
            for l in linhas for v in ROTULOS if l[v] is not None]

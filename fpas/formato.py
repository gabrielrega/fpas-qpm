"""Arredondamento e formatação de números, iguais nos relatórios e no painel."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def arredondar(v, casas=2):
    """Arredonda com o meio para longe do zero, como o navegador faz.

    O ``round`` do Python leva 1,45 a 1,4 (o número binário fica um pouco
    abaixo); o painel mostra 1,5. Com esta função, o mesmo valor aparece igual
    nos relatórios, nos cenários e no painel.

    Parameters
    ----------
    v : float
        Valor.
    casas : int, default 2
        Casas decimais.

    Returns
    -------
    float
        Valor arredondado.
    """
    return float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP))


def brasileiro(v, casas=2):
    """Número com vírgula decimal e ponto de milhar.

    Parameters
    ----------
    v : float
        Valor.
    casas : int, default 2
        Casas decimais.

    Returns
    -------
    str
        Texto formatado (`arredondar`).
    """
    return f"{arredondar(v, casas):,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")

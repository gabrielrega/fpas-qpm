"""Peso do hiato dos EUA na curva IS (``b3``) e a pandemia.

Reestima o núcleo pelo método do ADR 0046 (Taylor calibrada) em variantes:

- ``completo``: como hoje, com a pandemia na amostra;
- ``sem_covid``: sem o PIB do Brasil e o hiato dos EUA de 2020T1 a 2021T2;
- ``b3_zero``: ``sem_covid`` e sem o hiato dos EUA na IS.

A amostra vai até 2018T4 (só para ver os parâmetros), 2022T4 (janela
reservada, origens 2022T4–2025T3) ou até o fim da base (produção).

Uso: ``python -m analises.teste_hiato_eua <variante> <ate|tudo> --pasta DIR``
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from qpm import modelo as M

from . import estimacao_conjunta as EC
from . import teste_curva_is as T

MASCARA = ["L_GDP", "L_GDP_RW_GAP"]
"""Observáveis apagados na pandemia."""
PANDEMIA = pd.period_range("2020Q1", "2021Q2", freq="Q")
"""Trimestres apagados."""


def sem_pandemia(base):
    """Cópia da base sem PIB do Brasil e hiato dos EUA na pandemia.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral do QPM (unidades do modelo).

    Returns
    -------
    pandas.DataFrame
        Mesma base, com `MASCARA` em branco em `PANDEMIA`.
    """
    b = base.copy()
    b.loc[b.index.isin(PANDEMIA), MASCARA] = np.nan
    return b


def main(argv=None):
    """Linha de comando: estima uma variante e grava o JSON.

    Parameters
    ----------
    argv : list of str, optional
        Variante, fim da amostra e ``--pasta``.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("variante", choices=["completo", "sem_covid", "b3_zero"])
    ap.add_argument("ate")
    ap.add_argument("--pasta", default="/tmp/b3")
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    livres = [p for p in EC.LIVRES if p not in ("g1", "g2", "g3")]
    if a.variante != "completo":
        base = sem_pandemia(base)
    if a.variante == "b3_zero":
        livres.remove("b3")
        M.PARAMETROS["b3"] = 0.0
    r = EC.estimar(base, None if a.ate == "tudo" else a.ate, livres=livres, incerteza=a.ate == "tudo")
    r["parametros"].setdefault("b3", M.PARAMETROS["b3"])
    r.update(variante=a.variante, base=str(v))
    Path(a.pasta).mkdir(parents=True, exist_ok=True)
    Path(a.pasta, f"{a.variante}_{a.ate}.json").write_text(json.dumps(r, indent=1))
    print(a.variante, a.ate, r["convergiu"], r["segundos"], "s; b3 =", round(r["parametros"]["b3"], 3),
          "dp", round(r.get("dp", {}).get("b3", float("nan")), 3))


if __name__ == "__main__":
    main()

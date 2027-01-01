"""Desemprego (e NUCI) no filtro do hiato, com o bloco de trabalho reestimado.

O ADR 0054 ligou o desemprego no filtro com os parâmetros de Okun e os desvios
do bloco calibrados. Aqui eles são estimados junto com o núcleo (método do ADR
0046, Taylor calibrada), nas variantes:

- ``unr``: desemprego observado, sem a pandemia na amostra;
- ``mv``: desemprego e NUCI observados, sem a pandemia;
- ``unr_completo``: desemprego observado, com a pandemia.

Sem a pandemia: PIB, hiato dos EUA, desemprego e NUCI em branco de 2020T1 a
2021T2. As referências sem trabalho são de `analises.teste_hiato_eua`.

Uso: ``python -m analises.teste_hiato_trabalho <variante> <ate|tudo> --pasta DIR``
"""
from __future__ import annotations

import argparse
import json
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from qpm import modelo as M

from . import estimacao_conjunta as EC
from . import estimar_variancias as EV
from . import teste_curva_is as T
from .teste_hiato_eua import PANDEMIA, sem_pandemia

VARIANTES = {"unr": (["UNR"], True), "mv": (["UNR", "NUCI"], True), "unr_completo": (["UNR"], False)}
"""Variante: observáveis acrescentadas e se a pandemia fica em branco."""

OKUN = {"UNR": {"tau1": "beta", "tau2": "gama"}, "NUCI": {"kappa": "gama"}}
"""Parâmetros liberados por observável e a família da priori de cada um."""

DESVIOS = {"UNR": ["SHK_UNR_GAP", "SHK_UNR_BAR"], "NUCI": ["SHK_NUCI", "SHK_NUCI_BAR"]}
"""Desvios liberados por observável."""


@contextmanager
def observando(extras):
    """Acrescenta observáveis ao filtro enquanto o contexto está aberto.

    Parameters
    ----------
    extras : list of str
        ``"UNR"`` (desocupação, %) e ``"NUCI"`` (%).
    """
    antes = list(M.OBSERVAVEIS)
    try:
        M.OBSERVAVEIS[:] = antes + list(extras)
        yield
    finally:
        M.OBSERVAVEIS[:] = antes


def apagar_pandemia(base, extras):
    """Base sem PIB, hiato dos EUA e as observáveis extras na pandemia.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (unidades do modelo).
    extras : list of str
        Observáveis acrescentadas.

    Returns
    -------
    pandas.DataFrame
    """
    b = sem_pandemia(base)
    b.loc[b.index.isin(PANDEMIA), list(extras)] = np.nan
    return b


def estimar(base, variante, ate=None, incerteza=False):
    """Estimação conjunta com o bloco de trabalho.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (unidades do modelo).
    variante : str
        Chave de `VARIANTES`.
    ate : str, optional
        Último trimestre da amostra.
    incerteza : bool, default False
        Calcular o desvio a posteriori.

    Returns
    -------
    dict
        Saída de `analises.estimacao_conjunta.estimar`.
    """
    extras, mascara = VARIANTES[variante]
    if mascara:
        base = apagar_pandemia(base, extras)
    novos = {p: f for e in extras for p, f in OKUN[e].items()}
    livres = [p for p in EC.LIVRES if p not in ("g1", "g2", "g3")] + list(novos)
    fixos = [s for s in EV.FIXOS if s not in [d for e in extras for d in DESVIOS[e]]]
    familias, centros = dict(EC.LIVRES), dict(EC.CENTROS)
    try:
        EC.LIVRES.update(novos)
        EC.CENTROS.update({p: M.PARAMETROS[p] for p in novos})
        with observando(extras):
            return EC.estimar(base, ate, livres=livres, fixos_choques=fixos, incerteza=incerteza)
    finally:
        EC.LIVRES.clear(); EC.LIVRES.update(familias)
        EC.CENTROS.clear(); EC.CENTROS.update(centros)


def main(argv=None):
    """Linha de comando: estima uma variante e grava o JSON.

    Parameters
    ----------
    argv : list of str, optional
        Variante, fim da amostra e ``--pasta``.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("variante", choices=list(VARIANTES))
    ap.add_argument("ate")
    ap.add_argument("--pasta", default="/tmp/b3")
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    r = estimar(base, a.variante, None if a.ate == "tudo" else a.ate, incerteza=a.ate == "tudo")
    r.update(variante=a.variante, base=str(v))
    Path(a.pasta).mkdir(parents=True, exist_ok=True)
    Path(a.pasta, f"{a.variante}_{a.ate}.json").write_text(json.dumps(r, indent=1))
    print(a.variante, a.ate, r["convergiu"], r["segundos"], "s")


if __name__ == "__main__":
    main()

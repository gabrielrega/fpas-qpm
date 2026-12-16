"""Âncora da política monetária: meta percebida, meta do CMN ou uma mistura (ADR 0045).

A Selic do modelo reage ao núcleo esperado contra a meta efetiva do BC,
``(1 − k_meta)·meta percebida + k_meta·meta do CMN``. Com ``k_meta`` = 0 (até a
1.16.0), o BC do modelo persegue a meta percebida, que sobe junto com a
inflação; com 1, persegue só a meta do CMN.

1. **Perfil da verossimilhança** em ``k_meta`` e no prêmio de longo prazo
   (``prem_ss``, que fixa o juro neutro), com os desvios reestimados pelo método
   do ADR 0033.
2. **Pseudo-OOS** com dados finais, origens 2012T4–2024T4, alvos sem
   2020T1–2021T2, com a borda irregular típica ([ADR 0043]): IPCA em 4
   trimestres, Selic e PIB em 4 trimestres.

Uso: ``python -m analises.teste_ancora [--ks 0 0.5 1] [--prems 4.75 5.75]``
"""
from __future__ import annotations

import argparse
import itertools

import pandas as pd

from qpm import modelo as M
from qpm import motor

from . import estimar_variancias as EV
from . import teste_cunha as TC
from . import teste_curva_is as T
from . import teste_inflacao as TI

H = [1, 2, 4, 8]
"""Horizontes avaliados, em trimestres depois da origem."""


def perfil(base, ks, prems):
    """Log-verossimilhança (desvios reestimados) em cada par ``(k_meta, prem_ss)``.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (unidades do modelo).
    ks : list of float
        Valores de ``k_meta``.
    prems : list of float
        Valores de ``prem_ss`` (p.p.).

    Returns
    -------
    pandas.DataFrame
        Log-verossimilhança no máximo a posteriori, linhas ``prem_ss`` e colunas
        ``k_meta``.
    """
    orig = dict(M.PARAMETROS)
    tab = {}
    try:
        for p, k in itertools.product(prems, ks):
            M.PARAMETROS.update(orig)
            M.PARAMETROS.update({"k_meta": k, "prem_ss": p})
            tab[(p, k)] = EV.estimar(base)["ll_estimado"]
    finally:
        M.PARAMETROS.clear(); M.PARAMETROS.update(orig)
    return pd.Series(tab).unstack().rename_axis(index="prem_ss", columns="k_meta")


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_ancora``.

    Parameters
    ----------
    argv : list of str, optional
        ``--ks`` e ``--prems``: grades de ``k_meta`` e ``prem_ss``.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--ks", type=float, nargs="+", default=[0.0, 0.5, 1.0])
    ap.add_argument("--prems", type=float, nargs="+", default=[4.75, 5.75])
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    print(f"Base {v}; origens 2012T4–2024T4; alvos fora de 2020T1–2021T2; dados finais\n")
    print("Log-verossimilhança (desvios reestimados)")
    print(perfil(base, a.ks, a.prems).round(1).to_string())

    origens = list(pd.period_range("2012Q4", "2024Q4", freq="Q"))
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    P = {}
    for p, k in itertools.product(a.prems, a.ks):
        sol = motor.resolver(motor.ler_modelo({"k_meta": k, "prem_ss": p}))
        P[f"prem {p}, k {k}"] = TC.projecoes(base, sol, M.CHOQUES, origens, "tipica")
    for var, rot in [("ipca", "IPCA 4 trimestres"), ("selic", "Selic"), ("pib", "PIB 4 trimestres")]:
        rm, vi = {}, {}
        for n, df in P.items():
            rm[n], vi[n] = TI.erros(df, real, var, var)
        fmt = lambda d: pd.DataFrame(d).T.reindex(columns=H).rename(columns=lambda h: f"h={h}")
        print(f"\n{rot} — RMSE (p.p.), borda típica"); print(fmt(rm).round(2).to_string())
        print(f"{rot} — viés médio (p.p.)"); print(fmt(vi).round(2).to_string())


if __name__ == "__main__":
    main()

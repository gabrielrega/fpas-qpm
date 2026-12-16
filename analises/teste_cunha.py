"""Cunha do Focus 12 meses: persistência pela verossimilhança e teste fora da amostra (ADR 0044).

1. **Perfil da verossimilhança** em ``rho_e12`` (persistência da cunha entre o
   Focus 12 meses e a expectativa do modelo), com os desvios dos choques
   reestimados a cada valor pelo método do ADR 0033
   (`analises.estimar_variancias.estimar`).
2. **Pseudo-OOS** com dados finais, origens 2012T4–2024T4, alvos sem
   2020T1–2021T2: IPCA em 4 trimestres, Selic, PIB em 4 trimestres e o próprio
   Focus 12 meses, com a cunha sem persistência (até a 1.15.1) e persistente,
   sem borda e com a borda típica (`analises.teste_borda`).

Uso: ``python -m analises.teste_cunha [--rhos 0 0.3 0.5 0.7 0.9]``
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from qpm import modelo as M
from qpm import motor, rodada

from . import estimar_variancias as EV
from . import teste_borda as TB
from . import teste_curva_is as T
from . import teste_inflacao as TI

H = [1, 2, 4, 8]
"""Horizontes avaliados, em trimestres depois da origem."""


def solucao(rho):
    """Solução do modelo com outra persistência da cunha.

    Parameters
    ----------
    rho : float
        ``rho_e12``.

    Returns
    -------
    qpm.motor.Solucao
        Solução com o parâmetro trocado.
    """
    return motor.resolver(motor.ler_modelo({"rho_e12": rho}))


def perfil(base, rhos):
    """Log-verossimilhança (com os desvios reestimados) para cada persistência.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (unidades do modelo).
    rhos : list of float
        Valores de ``rho_e12``.

    Returns
    -------
    pandas.DataFrame
        Por ``rho``: ``ll`` (log-verossimilhança no máximo a posteriori) e
        ``sd_e12`` (desvio estimado da inovação da cunha, p.p.).
    """
    orig = dict(M.PARAMETROS)
    linhas = []
    try:
        for r in rhos:
            M.PARAMETROS["rho_e12"] = r
            res = EV.estimar(base)
            linhas.append({"rho": r, "ll": res["ll_estimado"], "sd_e12": res["desvios"]["SHK_E12"]})
    finally:
        M.PARAMETROS.clear(); M.PARAMETROS.update(orig)
    return pd.DataFrame(linhas).set_index("rho")


def projecoes(base, sol, desvios, origens, variante):
    """Projeções pseudo-OOS da base do modelo.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (dados finais).
    sol : qpm.motor.Solucao
        Solução do modelo.
    desvios : dict
        Desvios dos choques usados no filtro.
    origens : list of pandas.Period
        Origens (último trimestre com PIB).
    variante : str
        Borda: ``"sem"`` ou ``"tipica"`` (`analises.teste_borda.linhas_borda`).

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo``, ``ipca`` (4 trimestres, %), ``selic``
        (% a.a.), ``pib`` (4 trimestres, %) e ``focus`` (Focus 12 meses, %).
    """
    m = sol.modelo
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        f = rodada.filtrar(sol, base.iloc[: t + 1], TB.linhas_borda(base, t, variante), desvios=desvios)
        X, _ = motor.projetar(sol, f["xs"][-1], max(H), borda=f["borda"] if len(f["borda"]) else None)
        for h in H:
            if t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h],
                            "ipca": float(np.expm1(X[h - 1, m.idx("D4L_CPI")] / 100) * 100),
                            "selic": float(np.expm1(X[h - 1, m.idx("RS")] / 100) * 100),
                            "pib": float(X[h - 1, m.idx("D4L_GDP")]),
                            "focus": float(np.expm1(X[h - 1, m.idx("E12")] / 100) * 100)})
    return pd.DataFrame(reg)


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_cunha``.

    Parameters
    ----------
    argv : list of str, optional
        ``--rhos`` (valores do perfil) e ``--rho`` (o escolhido, para o
        pseudo-OOS; padrão: o de maior verossimilhança).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--rhos", type=float, nargs="+", default=[0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95])
    ap.add_argument("--rho", type=float)
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    print(f"Base {v}\n")
    pf = perfil(base, a.rhos)
    print("Perfil da verossimilhança (desvios reestimados a cada ρ)")
    print(pf.round(3).to_string())
    rho = a.rho if a.rho is not None else float(pf["ll"].idxmax())
    sd = float(pf.loc[rho, "sd_e12"]) if rho in pf.index else M.CHOQUES["SHK_E12"]
    print(f"\nPseudo-OOS: ρ = 0 (desvio 1,52) contra ρ = {rho} (desvio {sd:.2f}); demais desvios os da vintage")

    origens = list(pd.period_range("2012Q4", "2024Q4", freq="Q"))
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    real["focus"] = np.expm1(base["E12"] / 100) * 100
    V = {"ρ = 0": (solucao(0.0), dict(M.CHOQUES, SHK_E12=1.52)),
         f"ρ = {rho}": (solucao(rho), dict(M.CHOQUES, SHK_E12=sd))}
    P = {f"{n}, {b} borda": projecoes(base, s, d, origens, b) for n, (s, d) in V.items() for b in ("sem", "tipica")}
    for var, rot in [("ipca", "IPCA 4 trimestres"), ("selic", "Selic"), ("pib", "PIB 4 trimestres"),
                     ("focus", "Focus 12 meses (o próprio Focus projetado)")]:
        rm, vi = {}, {}
        for n, p in P.items():
            rm[n], vi[n] = TI.erros(p, real, var, var)
        fmt = lambda d: pd.DataFrame(d).T.reindex(columns=H).rename(columns=lambda h: f"h={h}")
        print(f"\n{rot} — RMSE (p.p.)"); print(fmt(rm).round(2).to_string())
        print(f"{rot} — viés médio (p.p.)"); print(fmt(vi).round(2).to_string())


if __name__ == "__main__":
    main()

"""Blocos centrais da Fase 5: variantes do QPM em pseudo-OOS (ADR 0054).

Compara com o modelo em uso, nas origens 2012T4–2025T3 (sem alvos em
2020–21), variantes de:

* **sem os fatores de produção no filtro**: só as observáveis até a 1.39.0
  (`qpm.modelo.OBSERVAVEIS_UNI`);
* **primário de equilíbrio**: ``prim_ss`` abaixo do que estabiliza a dívida, ou
  primário mais persistente;
* **juro neutro e prêmio**: ``prem_ss`` mais alto;
* **expectativa de mercado no juro real** (opção B da cunha, ADR 0044):
  ``RR = RS − E12``.

Parâmetros e desvios são os do modelo em uso, estimados com a amostra toda
(ADR 0046): a comparação mede a especificação, não a previsão em tempo real.
A janela 2022T4–2025T3 já foi usada como reservada (ADR 0047); aqui a janela é
a longa.

Uso: ``python -m analises.teste_fase5 [--variantes nome ...]``
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from qpm import modelo as M
from qpm import motor, rodada

from . import teste_borda as TB
from . import teste_curva_is as T
from . import teste_estimacao as TE
from . import teste_inflacao as TI

H = [1, 4, 8]
"""Horizontes avaliados, trimestres."""

VARIANTES = {
    "atual": {},
    "sem_fatores": {"obs": M.OBSERVAVEIS_UNI},
    "prim_ss_2": {"params": {"prim_ss": 2.0}},
    "prim_ss_0": {"params": {"prim_ss": 0.0}},
    "prim_ss_15": {"params": {"prim_ss": 1.5}},
    "rho_prim_099": {"params": {"rho_prim": 0.99}},
    "prem_ss_650": {"params": {"prem_ss": 6.50}, "prim_ss_coerente": True},
    "prem_ss_725": {"params": {"prem_ss": 7.25}, "prim_ss_coerente": True},
    "prem_ss_725_prim_15": {"params": {"prem_ss": 7.25, "prim_ss": 1.5}},
    "rr_mercado": {"eqs": {"RR =": "RR = RS - E12"}},
    "sem_petroleo": {"params": {"a_oil": 0.0}},
}
"""Variantes: parâmetros a trocar, equações a substituir (pelo início do
texto) e observáveis do filtro. ``prim_ss_coerente`` recalcula ``prim_ss``
para estabilizar a dívida com o novo prêmio."""


def resolver(v):
    """Solução do modelo numa variante.

    Altera `qpm.modelo` temporariamente e restaura no fim.

    Parameters
    ----------
    v : dict
        Entrada de `VARIANTES`.

    Returns
    -------
    qpm.motor.Solucao
    """
    eqs, P0 = list(M.EQUACOES), dict(M.PARAMETROS)
    try:
        M.PARAMETROS.update(v.get("params", {}))
        if v.get("prim_ss_coerente"):
            P = M.PARAMETROS
            P["prim_ss"] = P["div_ss"] / 100 * (P["rrrw_ss"] + P["dz_ss"] + P["prem_ss"] - P["g_ss"])
        for ini, nova in v.get("eqs", {}).items():
            i = [k for k, e in enumerate(M.EQUACOES) if e.startswith(ini)][0]
            M.EQUACOES[i] = nova
        return motor.resolver(motor.ler_modelo())
    finally:
        M.EQUACOES[:] = eqs
        M.PARAMETROS.clear()
        M.PARAMETROS.update(P0)


def projecoes(base, sol, origens, obs=None):
    """Projeções pseudo-OOS com a borda típica.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    sol : qpm.motor.Solucao
        Solução.
    origens : list of pandas.Period
        Origens.
    obs : list of str, optional
        Observáveis do filtro.

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo``, ``ipca`` (4 trimestres, %), ``selic`` (% a.a.),
        ``pib`` (4 trimestres, %) e ``prim`` (primário em 12 meses, % do PIB).
    """
    m = sol.modelo
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        f = rodada.filtrar(sol, base.iloc[: t + 1], TB.linhas_borda(base, t, "tipica"), observaveis=obs)
        X, _ = motor.projetar(sol, f["xs"][-1], max(H), borda=f["borda"] if len(f["borda"]) else None)
        for h in H:
            if t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h],
                            "ipca": float(np.expm1(X[h - 1, m.idx("D4L_CPI")] / 100) * 100),
                            "selic": float(np.expm1(X[h - 1, m.idx("RS")] / 100) * 100),
                            "pib": float(X[h - 1, m.idx("D4L_GDP")]), "prim": float(X[h - 1, m.idx("PRIM_T")])})
    return pd.DataFrame(reg)


def avaliar(variantes, origens=None, base=None):
    """RMSE, viés e Diebold-Mariano contra o modelo em uso.

    Parameters
    ----------
    variantes : list of str
        Nomes de `VARIANTES` (``"atual"`` sempre entra).
    origens : list of pandas.Period, optional
        Padrão: 2012T4–2025T3 sem 2020–21.
    base : pandas.DataFrame, optional
        Base trimestral (padrão: a da vintage mais recente).

    Returns
    -------
    pandas.DataFrame
        Uma linha por variante, variável e horizonte: ``rmse``, ``vies``,
        ``dm`` e ``p`` (contra ``atual``), ``n``.
    """
    if base is None:
        v, base = T.ler_base()
    covid = set(T.COVID)
    origens = origens or [o for o in pd.period_range("2012Q4", "2025Q3", freq="Q") if o in base.index and o not in covid]
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    real["prim"] = base["PRIM_T"]
    P = {}
    for n in ["atual"] + [x for x in variantes if x != "atual"]:
        P[n] = projecoes(base, resolver(VARIANTES[n]), origens, VARIANTES[n].get("obs"))
    lin = []
    for var in ("ipca", "selic", "pib", "prim"):
        for h in H:
            e0 = TE.erros_por_alvo(P["atual"], real, var, var, h)
            e0 = e0[~e0.index.isin(covid) & e0.notna()]
            for n, p in P.items():
                e = TE.erros_por_alvo(p, real, var, var, h).reindex(e0.index)
                ok = e.notna()
                dm = (np.nan, np.nan) if n == "atual" or ok.sum() < 2 * h + 2 else TE.diebold_mariano(e[ok], e0[ok], h)
                lin.append({"variante": n, "var": var, "h": h, "rmse": float(np.sqrt(np.mean(e[ok] ** 2))),
                            "vies": float(np.mean(e[ok])), "dm": dm[0], "p": dm[1], "n": int(ok.sum())})
    return pd.DataFrame(lin)


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_fase5``.

    Parameters
    ----------
    argv : list of str, optional
        ``--variantes``: nomes de `VARIANTES` (padrão: todas).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--variantes", nargs="+", default=list(VARIANTES))
    a = ap.parse_args(argv)
    r = avaliar(a.variantes)
    for var in ("ipca", "selic", "pib", "prim"):
        t = r[r["var"] == var].pivot(index="variante", columns="h", values=["rmse", "vies", "p"])
        print(f"\n{var}"); print(t.round(2).to_string())


if __name__ == "__main__":
    main()

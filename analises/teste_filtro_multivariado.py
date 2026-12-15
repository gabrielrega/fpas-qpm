"""Teste do filtro multivariado (desemprego e utilização da capacidade).

Compara o filtro com e sem as novas observáveis:
1. Revisão do hiato: hiato estimado com dados até cada origem contra o
   estimado com a amostra toda (o problema das pontas).
2. Pseudo-OOS do PIB em 4 trimestres, como em teste_curva_is.

Uso: ``python -m analises.teste_filtro_multivariado [--base base.csv]``
A base precisa ter as colunas UNR e NUCI (vintages a partir da 0.7.0). O modelo
em produção usa o filtro univariado; este teste liga UNR e NUCI só aqui.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from qpm import modelo as M
from qpm import motor

from . import teste_curva_is as T


def revisoes(base, sol, origens, sem=()):
    """Revisão do hiato: estimado na hora contra o da amostra toda.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral com ``UNR`` e ``NUCI``.
    sol : qpm.motor.Solucao
        Solução do modelo.
    origens : list of pandas.Period
        Origens.
    sem : tuple of str, optional
        Observáveis ignoradas (``("UNR", "NUCI")`` dá o filtro univariado).

    Returns
    -------
    revisoes : pandas.DataFrame
        Hiato na hora e final por origem, %.
    final : numpy.ndarray
        Hiato com a amostra toda, %, trimestral.
    """
    m = sol.modelo
    obs = M.OBSERVAVEIS_MV
    Y = base.reindex(columns=obs).copy()
    for c in sem:
        Y[c] = np.nan
    Y = Y.to_numpy(float)
    final = motor.kalman(sol, Y, obs)
    ig = m.idx("L_GDP_GAP")
    linhas = []
    for o in origens:
        t = base.index.get_loc(o)
        xs = motor.kalman(sol, Y[: t + 1], obs)
        linhas.append({"origem": o, "na_hora": xs[-1, ig], "final": final[t, ig]})
    return pd.DataFrame(linhas).set_index("origem"), final[:, ig]


def main():
    """Linha de comando: ``python -m analises.teste_filtro_multivariado [--base csv]``."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="")
    a = ap.parse_args()
    if a.base:
        base = pd.read_csv(a.base)
        base["trimestre"] = pd.PeriodIndex(base["trimestre"], freq="Q")
        base = base.set_index("trimestre")
    else:
        _, base = T.ler_base()
    sol = motor.resolver(motor.ler_modelo())
    origens = list(pd.period_range("2012Q4", "2024Q4", freq="Q"))
    origens = [o for o in origens if o not in T.COVID]

    print("1) Revisão do hiato (na hora − amostra toda), p.p.")
    res = {}
    for nome, sem in [("univariado (só PIB e inflação)", ("UNR", "NUCI")), ("multivariado", ())]:
        r, fin = revisoes(base, sol, origens, sem)
        d = r["na_hora"] - r["final"]
        res[nome] = fin
        print(f"   {nome:32s} RMS {np.sqrt((d**2).mean()):.2f}  média {d.mean():+.2f}  "
              f"correlação na hora × final {r.corr().iloc[0, 1]:.2f}")
    print("\n   Hiato final em datas-chave (%):")
    idx = [pd.Period(q, freq="Q") for q in ["2009Q1", "2014Q1", "2016Q4", "2019Q4", "2022Q2", "2024Q4", str(base.index[-1])]]
    t = pd.DataFrame({k: pd.Series(v, index=base.index).reindex(idx) for k, v in res.items()})
    print(t.round(1).to_string())

    print("\n2) Pseudo-OOS do PIB em 4 trimestres, RMSE em p.p.")
    tab = {"AR(1) do crescimento": T.rmse(T.ar1(base, origens), base),
           "univariado": T.rmse(T.pseudo_oos(base, sol, origens, sem=("UNR", "NUCI"), obs=M.OBSERVAVEIS_MV), base),
           "multivariado": T.rmse(T.pseudo_oos(base, sol, origens, obs=M.OBSERVAVEIS_MV), base)}
    t = pd.DataFrame(tab).T[[1, 2, 4, 6, 8]]
    t.columns = [f"h={h}" for h in t.columns]
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()

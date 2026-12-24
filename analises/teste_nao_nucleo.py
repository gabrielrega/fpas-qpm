"""Não-núcleo com os satélites de alimentos e de administrados juntos (ADR 0076).

Fora da amostra, desde 2014T4 (início dos administrados por item), 1, 2 e 4
trimestres à frente, sem alvos em 2020–21: o não-núcleo (tri anualizado, %) com
os dois grupos dos satélites, só um deles, nenhum (satélite de IPCA) e o AR(1).

Uso: ``python -m analises.teste_nao_nucleo``
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from blocos.inflacao_grupos import trimestral
from qpm.modelo import PESOS_GRUPOS as W
from satelites import precos_comum as pc
from satelites.administrados import administrados_modelo as adm
from satelites.alimentos import alimentos_modelo as alim


def main():
    """Roda o teste.

    Returns
    -------
    pandas.DataFrame
        Uma linha por combinação e horizonte: RMSE (p.p. a.a.) do modelo, do
        AR(1) e do satélite de IPCA, p de Diebold-Mariano contra os dois e n.
    """
    da, dm = alim.coleta(), adm.coleta()
    q = alim.trimestral(da)
    v, w = adm.itens_completos(dm)
    g = pd.DataFrame({"alim": q["alim"], "adm": trimestral({"adm": dm["grupos"]["adm"]})["adm"]}).dropna()
    wa, wm = (W[k] / (W["alim"] + W["adm"]) for k in ("alim", "adm"))
    real = wa * g["alim"] + wm * g["adm"]
    os_ = pd.period_range(adm.INICIO_OOS, real.index[-1], freq="Q")
    base = pc.base_ipca()
    ref = {k: pc.grupo_no_satelite_ipca(base, k, os_) for k in ("alim", "adm")}
    comum = [o for o in os_ if o in ref["alim"] and o in ref["adm"]]
    pa = {o: alim.prever(q, da["agro"], o)[0] for o in comum}
    pm = {o: adm.prever(dm, v, w, o) for o in comum}
    junto = {o: wa * np.asarray(ref["alim"][o]) + wm * np.asarray(ref["adm"][o]) for o in comum}
    casos = {"os dois": lambda o: wa * pa[o] + wm * pm[o], "só alimentos": lambda o: wa * pa[o] + wm * np.asarray(ref["adm"][o]),
             "só administrados": lambda o: wa * np.asarray(ref["alim"][o]) + wm * pm[o]}
    lin = []
    for nome, f in casos.items():
        for h, a in pc.avaliar(real, lambda o, f=f: f(o) if o in pa else [float("nan")], junto, adm.INICIO_OOS).items():
            lin.append({"caso": nome, "h": h, **a})
    t = pd.DataFrame(lin)
    print(t.round(2).to_string(index=False))
    return t


if __name__ == "__main__":
    main()

"""Potencial pela função de produção contra o filtro até a 1.39.0 (ADR 0084).

Compara o modelo em uso com o anterior (``anterior``: potencial em passeio
aleatório, sem desemprego, capacidade, capital nem força de trabalho no filtro),
os dois reestimados pelo método do ADR 0046 com a mesma amostra:

1. erro fora da amostra de IPCA, Selic e PIB, com a borda típica, na janela
   2022T4–2025T3 (parâmetros até 2022T4) e desde 2012 (parâmetros da amostra toda);
2. revisão do hiato entre a hora e a amostra toda.

As variantes testadas e deixadas de fora (só o desemprego no filtro, sem a
capacidade, medida pronta do satélite) estão no branch ``lab/hiato-eua-b3``.

Uso: ``python -m analises.teste_funcao_producao [--com-pandemia]``
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager

import numpy as np
import pandas as pd

from qpm import modelo as M
from qpm import motor

from . import estimacao_conjunta as EC
from . import teste_cunha as TC
from . import teste_curva_is as T
from . import teste_estimacao as TE
from . import teste_inflacao as TI

ANTES = {
    "L_GDP_BAR =": "L_GDP_BAR = L_GDP_BAR{-1} + DLA_GDP_BAR/4 + SHK_L_GDP_BAR",
    "DLA_GDP_BAR =": "DLA_GDP_BAR = rho_g*DLA_GDP_BAR{-1} + (1-rho_g)*g_ss + SHK_DLA_GDP_BAR",
    "DLA_PTF_BAR =": "DLA_PTF_BAR = 0*DLA_PTF_BAR{-1}",
}
"""Equações do potencial até a 1.39.0 (pelo início da equação trocada)."""
FORA = ["tau1", "tau2", "kappa", "rho_k", "c_k", "rho_ftg", "g1", "g2", "g3"]
"""Parâmetros que o modelo anterior não estimava."""


@contextmanager
def especificacao(nome):
    """Modelo em uso (``"atual"``) ou o até a 1.39.0 (``"anterior"``).

    Parameters
    ----------
    nome : str
        ``"atual"`` ou ``"anterior"``.
    """
    eqs, obs = list(M.EQUACOES), list(M.OBSERVAVEIS)
    try:
        if nome == "anterior":
            M.EQUACOES[:] = [next((n for k, n in ANTES.items() if e.startswith(k)), e) for e in eqs]
            M.OBSERVAVEIS[:] = M.OBSERVAVEIS_UNI
        yield
    finally:
        M.EQUACOES[:], M.OBSERVAVEIS[:] = eqs, obs


def estimar(base, nome, ate=None):
    """Estimação conjunta de uma especificação, com a Taylor calibrada.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (unidades do modelo).
    nome : str
        Ver `especificacao`.
    ate : str, optional
        Último trimestre da amostra.

    Returns
    -------
    dict
        Saída de `analises.estimacao_conjunta.estimar`.
    """
    fora = FORA if nome == "anterior" else ["g1", "g2", "g3"]
    fixos = ["SHK_D4L_CPI_META", "SHK_DLA_POIL"]
    if nome == "anterior":
        fixos += ["SHK_UNR_GAP", "SHK_UNR_BAR", "SHK_NUCI", "SHK_NUCI_BAR", "SHK_DLA_CAP", "SHK_DLA_FT_BAR", "SHK_L_FT_GAP"]
    with especificacao(nome):
        return EC.estimar(base, ate, livres=[p for p in EC.LIVRES if p not in fora], fixos_choques=fixos)


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_funcao_producao``.

    Parameters
    ----------
    argv : list of str, optional
        ``--com-pandemia``: o modelo anterior como foi estimado, com 2020–21.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--com-pandemia", action="store_true")
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    bases = {"anterior": base if a.com_pandemia else EC.sem_pandemia(base), "atual": EC.sem_pandemia(base)}
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    covid = set(T.COVID)
    est = {}
    for rot, ate, ini in (("reservada (2022T4–2025T3)", "2022Q4", "2022Q4"), ("desde 2012, parâmetros da amostra toda", None, "2012Q4")):
        origens = [o for o in pd.period_range(ini, "2025Q3", freq="Q") if o not in covid]
        P = {}
        for n, b in bases.items():
            est[n] = estimar(b, n, ate)
            with especificacao(n):
                sol = motor.resolver(motor.ler_modelo(dict(M.PARAMETROS, **est[n]["parametros"])))
                P[n] = TC.projecoes(b, sol, est[n]["desvios"], origens, "tipica")
        print(f"\nRMSE (viés), p.p., janela {rot}")
        for var in ("ipca", "selic", "pib"):
            for h in (4, 8):
                e = {n: TE.erros_por_alvo(p, real, var, var, h) for n, p in P.items()}
                e = {n: s[~s.index.isin(covid) & s.notna()] for n, s in e.items()}
                i = e["atual"].index.intersection(e["anterior"].index)
                p = TE.diebold_mariano(e["atual"][i], e["anterior"][i], h)[1] if len(i) >= 2 * h + 2 else float("nan")
                print(f"  {var:6s} h={h}  " + "  ".join(f"{n} {np.sqrt((s[i] ** 2).mean()):.2f} ({s[i].mean():+.2f})" for n, s in e.items()) + f"  p = {p:.2f}")
    print("\nRevisão do hiato, 2012T4–2024T4 (na hora − amostra toda), p.p.")
    for n, b in bases.items():
        with especificacao(n):
            sol = motor.resolver(motor.ler_modelo(dict(M.PARAMETROS, **est[n]["parametros"])))
            obs, ig = list(M.OBSERVAVEIS), sol.modelo.idx("L_GDP_GAP")
            Y = b.reindex(columns=obs).to_numpy(float)
            final = motor.kalman(sol, Y, obs, desvios=est[n]["desvios"])[:, ig]
            d = []
            for o in pd.period_range("2012Q4", "2024Q4", freq="Q"):
                if o not in covid:
                    t = base.index.get_loc(o)
                    d.append((motor.kalman(sol, Y[: t + 1], obs, desvios=est[n]["desvios"])[-1, ig], final[t]))
        d = np.array(d)
        print(f"  {n:9s} RMS {np.sqrt(((d[:, 0] - d[:, 1]) ** 2).mean()):.2f}  correlação {np.corrcoef(d.T)[0, 1]:.2f}")


if __name__ == "__main__":
    main()

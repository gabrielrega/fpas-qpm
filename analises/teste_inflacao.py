"""Teste fora da amostra do lado da inflação e dos juros do QPM.

Pseudo-OOS (dados finais, filtro e projeção refeitos a cada origem, origens
2012T4–2024T4, alvos fora de 2020T1–2021T2):
- IPCA em 4 trimestres (≈ 12 meses) em h = 1, 2, 4, 8, contra o Focus
  12 meses à frente (só h = 4), o passeio aleatório (12 meses fica igual) e
  um AR(1) da inflação trimestral;
- Selic (média do trimestre) em h = 1, 2, 4, 8, contra o passeio aleatório.
Variantes: parâmetros do choque de oferta (rho_n, a4), meta do CMN no lugar
da meta percebida e inércia pelo último trimestre.

Uso: ``python -m analises.teste_inflacao --focus12m <csv trimestral do Focus 12m>``
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from qpm import modelo as M
from qpm import motor

from . import teste_curva_is as T

H = [1, 2, 4, 8]


def variante(subs=None, params=None):
    """Resolve o modelo com equações ou parâmetros alternativos.

    Parameters
    ----------
    subs : list of tuple, optional
        Pares (início da equação, equação nova).
    params : dict, optional
        Parâmetros a trocar.

    Returns
    -------
    qpm.motor.Solucao
        Solução da variante.
    """
    eqs = list(M.EQUACOES); P0 = dict(M.PARAMETROS)
    try:
        for ini, nova in (subs or []):
            i = [k for k, e in enumerate(M.EQUACOES) if e.startswith(ini)][0]
            M.EQUACOES[i] = nova
        M.PARAMETROS.update(params or {})
        return motor.resolver(motor.ler_modelo())
    finally:
        M.EQUACOES[:] = eqs; M.PARAMETROS.clear(); M.PARAMETROS.update(P0)


def projecoes(base, sol, origens):
    """Projeções pseudo-OOS do IPCA e da Selic.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    sol : qpm.motor.Solucao
        Solução do modelo.
    origens : list of pandas.Period
        Origens.

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo``, ``ipca`` (4 trimestres, % comum) e
        ``selic`` (média do trimestre, % a.a. comum), para h em `H`.
    """
    m = sol.modelo
    Y = base.reindex(columns=M.OBSERVAVEIS).to_numpy(float)
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        xs = motor.kalman(sol, Y[: t + 1], M.OBSERVAVEIS)
        X, _ = motor.projetar(sol, xs[-1], max(H))
        for h in H:
            if t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h],
                            "ipca": float(np.expm1(X[h - 1, m.idx("D4L_CPI")] / 100) * 100),
                            "selic": float(np.expm1(X[h - 1, m.idx("RS")] / 100) * 100)})
    return pd.DataFrame(reg)


def realizados(base):
    """Valores realizados nas mesmas medidas das projeções.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.

    Returns
    -------
    pandas.DataFrame
        ``ipca`` (4 trimestres, %) e ``selic`` (% a.a.), trimestrais.
    """
    pi = base["DLA_CPI"]
    d4 = pi.rolling(4).mean()
    return pd.DataFrame({"ipca": np.expm1(d4 / 100) * 100, "selic": np.expm1(base["RS"] / 100) * 100})


def benchmarks(base, origens, focus12):
    """Benchmarks do IPCA e da Selic: Focus 12 meses (h = 4), passeio aleatório e
    AR(1) da inflação trimestral.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    origens : list of pandas.Period
        Origens.
    focus12 : pandas.Series
        Focus 12 meses, trimestral, %.

    Returns
    -------
    pandas.DataFrame
        Previsões de cada benchmark por origem e horizonte.
    """
    real = realizados(base)
    pi = base["DLA_CPI"]
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        s = pi.iloc[: t + 1].dropna()
        s = s[~s.index.isin(T.COVID)]
        b = np.polyfit(s.values[:-1], s.values[1:], 1)
        x = list(pi.iloc[t - 3: t + 1].values)
        for h in range(1, max(H) + 1):
            x.append(b[1] + b[0] * x[-1])
            if h in H and t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h],
                            "ar1_ipca": float(np.expm1(np.mean(x[-4:]) / 100) * 100),
                            "pa_ipca": real["ipca"].iloc[t], "pa_selic": real["selic"].iloc[t],
                            "focus_ipca": focus12.get(o, np.nan) if h == 4 else np.nan})
    return pd.DataFrame(reg)


def erros(prev, real, col, alvo_col):
    """RMSE e viés por horizonte, sem alvos da COVID.

    Parameters
    ----------
    prev : pandas.DataFrame
        Previsões.
    real : pandas.DataFrame
        Saída de `realizados`.
    col : str
        Coluna da previsão.
    alvo_col : str
        Coluna do realizado.

    Returns
    -------
    rmse : pandas.Series
        RMSE por horizonte, p.p.
    vies : pandas.Series
        Erro médio (previsto − realizado) por horizonte, p.p.
    """
    d = prev.copy()
    d["real"] = d["alvo"].map(real[alvo_col])
    d = d[~d["alvo"].isin(T.COVID)]
    d["e"] = d[col] - d["real"]
    g = d.groupby("h")["e"]
    return (g.apply(lambda e: np.sqrt((e ** 2).mean())), g.mean())


def main():
    """Linha de comando: ``python -m analises.teste_inflacao --focus12m <csv>``."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--focus12m", required=True)
    a = ap.parse_args()
    v, base = T.ler_base()
    f = pd.read_csv(a.focus12m)
    focus12 = pd.Series(f.iloc[:, 1].values, index=pd.PeriodIndex(f.iloc[:, 0], freq="Q"))
    origens = list(pd.period_range("2012Q4", "2024Q4", freq="Q"))
    real = realizados(base)

    cx = "DLA_CPIX = "
    pm = M.PARAMETROS
    atual = f"em uso (ρn {pm['rho_n']:.2f}; a4 {pm['a4']:.2f})"   # rótulo lido da calibração, nunca fixo
    V = {
        atual: variante(),
        "ρn = 0,0": variante(params={"rho_n": 0.0}),
        "ρn = 0,6": variante(params={"rho_n": 0.6}),
        "a4 = 0": variante(params={"a4": 0.0}),
        "a4 = 0,25": variante(params={"a4": 0.25}),
        "inércia pelo último tri": variante([(cx, "DLA_CPIX = a1*DLA_CPIX{-1} + (1-a1)*DLA_CPIX{+1} + a2*RMC + a4*(DLA_CPIN{-1} - DLA_CPIX{-1}) + SHK_DLA_CPIX")]),
    }
    P = {n: projecoes(base, s, origens) for n, s in V.items()}
    base_cmn = base.copy()
    base_cmn["D4L_CPI_TAR"] = 100 * np.log1p(base["META_CMN"] / 100)
    P["meta do CMN (não a percebida)"] = projecoes(base_cmn, V[atual], origens)
    B = benchmarks(base, origens, focus12)

    def tabela(var, bench):
        rm, vi = {}, {}
        for n, col in bench:
            rm[n], vi[n] = erros(B, real, col, var)
        for n, p in P.items():
            rm[n], vi[n] = erros(p, real, var, var)
        fmt = lambda d: pd.DataFrame(d).T.reindex(columns=H).rename(columns=lambda h: f"h={h}")
        return fmt(rm), fmt(vi)

    print(f"Vintage {v}; origens 2012T4–2024T4; alvos fora de 2020T1–2021T2\n")
    r, b = tabela("ipca", [("Focus 12m", "focus_ipca"), ("passeio aleatório", "pa_ipca"), ("AR(1) tri", "ar1_ipca")])
    print("IPCA 4 trimestres — RMSE (p.p.)"); print(r.round(2).to_string())
    print("\nIPCA 4 trimestres — viés médio (previsto − realizado, p.p.)"); print(b.round(2).to_string())
    r, b = tabela("selic", [("passeio aleatório", "pa_selic")])
    print("\nSelic — RMSE (p.p.)"); print(r.round(2).to_string())
    print("\nSelic — viés médio (p.p.)"); print(b.round(2).to_string())


if __name__ == "__main__":
    main()

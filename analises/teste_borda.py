"""Teste fora da amostra da borda irregular (ADR 0043).

Pseudo-OOS com dados finais, origens 2012T4–2024T4 (a origem é o último
trimestre com PIB), alvos fora de 2020T1–2021T2. Compara a base do modelo:

- **sem borda** (até a 1.14.0): filtro só até a origem;
- **borda de dezembro**: o trimestre seguinte entra só com Selic, câmbio
  nominal, Focus 12 meses e meta percebida (`qpm.dados.OBS_PARCIAIS`), a
  situação entre a divulgação do PIB e o fim do trimestre;
- **borda típica**: o trimestre seguinte entra fechado (todas as observáveis
  menos o PIB) e o outro com as parciais, a situação na maior parte do ano.

As parciais entram com a média do trimestre inteiro (com dados finais não há
como refazer as médias de meses avulsos), então o ganho medido é um teto.
Medidas: IPCA em 4 trimestres, Selic (média do trimestre) e PIB em 4
trimestres, em h = 1, 2, 4, 8 trimestres depois da origem. Referências: AR(1)
da inflação trimestral e Focus 12 meses (h = 4) na origem, e o AR(1) com o
trimestre seguinte fechado (comparação justa para a borda típica).

Uso: ``python -m analises.teste_borda``
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from qpm import dados, motor, rodada
from qpm import modelo as M

from . import teste_curva_is as T
from . import teste_inflacao as TI

H = [1, 2, 4, 8]
"""Horizontes avaliados, em trimestres depois da origem."""


def linhas_borda(base, t, variante):
    """Linhas da borda para a origem na posição `t` da base.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (dados finais), nas unidades do modelo.
    t : int
        Posição da origem (último trimestre com PIB).
    variante : str
        ``"sem"``, ``"dezembro"`` ou ``"tipica"``.

    Returns
    -------
    pandas.DataFrame or None
        Linhas da borda nas unidades do modelo (colunas `modelo.OBSERVAVEIS` e
        ``L_S``), ou ``None`` sem borda.
    """
    if variante == "sem":
        return None
    cols = list(M.OBSERVAVEIS) + ["L_S"]
    b = base.iloc[t + 1: t + 3].copy()
    b["L_S"] = 100 * np.log(b["PTAX"])
    b = b.reindex(columns=cols).astype(float)
    b["L_GDP"] = np.nan
    so_parciais = [c for c in cols if c not in dados.OBS_PARCIAIS]
    if variante == "dezembro":
        b = b.iloc[:1]
        b.loc[b.index[0], so_parciais] = np.nan
    else:
        b.loc[b.index[1], so_parciais] = np.nan
    return b


def projecoes(base, sol, origens, variante):
    """Projeções pseudo-OOS da base do modelo numa variante da borda.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (dados finais).
    sol : qpm.motor.Solucao
        Solução do modelo.
    origens : list of pandas.Period
        Origens.
    variante : str
        ``"sem"``, ``"dezembro"`` ou ``"tipica"`` (ver `linhas_borda`).

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo``, ``ipca`` (4 trimestres, %), ``selic``
        (% a.a.) e ``pib`` (4 trimestres, %).
    """
    m = sol.modelo
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        b = linhas_borda(base, t, variante)
        f = rodada.filtrar(sol, base.iloc[: t + 1], b)
        X, _ = motor.projetar(sol, f["xs"][-1], max(H), borda=f["borda"] if len(f["borda"]) else None)
        for h in H:
            if t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h],
                            "ipca": float(np.expm1(X[h - 1, m.idx("D4L_CPI")] / 100) * 100),
                            "selic": float(np.expm1(X[h - 1, m.idx("RS")] / 100) * 100),
                            "pib": float(X[h - 1, m.idx("D4L_GDP")])})
    return pd.DataFrame(reg)


def ar1_com_trimestre(base, origens):
    """AR(1) da inflação trimestral com o trimestre seguinte à origem conhecido.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    origens : list of pandas.Period
        Origens.

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo`` e ``ar1_ipca`` (4 trimestres, %).
    """
    pi = base["DLA_CPI"]
    reg = []
    for o in origens:
        t = base.index.get_loc(o) + 1
        s = pi.iloc[: t + 1].dropna()
        s = s[~s.index.isin(T.COVID)]
        b = np.polyfit(s.values[:-1], s.values[1:], 1)
        x = list(pi.iloc[t - 3: t + 1].values)
        prev = {1: np.mean(x[-4:])}
        for h in range(2, max(H) + 1):
            x.append(b[1] + b[0] * x[-1])
            prev[h] = np.mean(x[-4:])
        for h in H:
            if t - 1 + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t - 1 + h],
                            "ar1_ipca": float(np.expm1(prev[h] / 100) * 100)})
    return pd.DataFrame(reg)


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_borda``.

    Parameters
    ----------
    argv : list of str, optional
        Argumentos (``--base`` com o CSV de uma vintage; padrão: a mais recente).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    a = ap.parse_args(argv)
    if a.base:
        v = a.base
        base = pd.read_csv(a.base)
        base["trimestre"] = pd.PeriodIndex(base["trimestre"], freq="Q")
        base = base.set_index("trimestre")
    else:
        v, base = T.ler_base()
    sol = motor.resolver(motor.ler_modelo())
    origens = list(pd.period_range("2012Q4", "2024Q4", freq="Q"))
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    focus12 = np.expm1(base["E12"] / 100) * 100
    B = TI.benchmarks(base, origens, focus12)
    B2 = ar1_com_trimestre(base, origens)
    P = {"sem borda": projecoes(base, sol, origens, "sem"),
         "borda de dezembro": projecoes(base, sol, origens, "dezembro"),
         "borda típica": projecoes(base, sol, origens, "tipica")}

    def tabela(var, bench):
        rm, vi = {}, {}
        for n, (df, col) in bench.items():
            rm[n], vi[n] = TI.erros(df, real, col, var)
        for n, p in P.items():
            rm[n], vi[n] = TI.erros(p, real, var, var)
        fmt = lambda d: pd.DataFrame(d).T.reindex(columns=H).rename(columns=lambda h: f"h={h}")
        return fmt(rm), fmt(vi)

    print(f"Base {v}; origens 2012T4–2024T4; alvos fora de 2020T1–2021T2; dados finais\n")
    r, b = tabela("ipca", {"Focus 12m (na origem)": (B, "focus_ipca"), "AR(1) tri": (B, "ar1_ipca"),
                           "AR(1) tri, trimestre seguinte fechado": (B2, "ar1_ipca")})
    print("IPCA 4 trimestres — RMSE (p.p.)"); print(r.round(2).to_string())
    print("\nIPCA 4 trimestres — viés médio (previsto − realizado, p.p.)"); print(b.round(2).to_string())
    r, b = tabela("selic", {"passeio aleatório": (B, "pa_selic")})
    print("\nSelic — RMSE (p.p.)"); print(r.round(2).to_string())
    print("\nSelic — viés médio (p.p.)"); print(b.round(2).to_string())
    r, b = tabela("pib", {})
    print("\nPIB 4 trimestres — RMSE (p.p.)"); print(r.round(2).to_string())
    print("\nPIB 4 trimestres — viés médio (p.p.)"); print(b.round(2).to_string())


if __name__ == "__main__":
    main()

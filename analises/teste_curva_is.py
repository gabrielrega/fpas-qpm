"""Teste da curva IS do QPM.

1. Estimação de uma equação IS com medidas independentes do modelo: hiato e
   hiato do câmbio real pelo filtro HP; juro real ex ante pelo mercado
   (Selic − Focus 12 meses), com o neutro pela tendência HP.
2. Pseudo-OOS do PIB (variação em 4 trimestres) com variantes da IS, contra
   AR(1) do crescimento trimestral. Dados finais (não em tempo real).

Uso: ``python -m analises.teste_curva_is --focus12m <csv trimestral do Focus 12m>``
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.filters.hp_filter import hpfilter

from qpm import chave_vintage
from qpm import modelo as M
from qpm import motor

RAIZ = Path(__file__).resolve().parent.parent
COVID = pd.period_range("2020Q1", "2021Q2", freq="Q")


def ler_base():
    """Base trimestral da vintage mais recente.

    Returns
    -------
    vintage : str
        Nome da vintage.
    base : pandas.DataFrame
        Base trimestral nas unidades do modelo (`qpm.dados.montar`). Em
        vintages anteriores à 1.17.0, a meta do CMN em taxa contínua
        (``D4L_CPI_META``) é refeita da coluna ``META_CMN``.
    """
    v = sorted((p.name for p in (RAIZ / "vintages").iterdir()), key=chave_vintage)[-1]
    b = pd.read_csv(RAIZ / "vintages" / v / "base.csv")
    b["trimestre"] = pd.PeriodIndex(b["trimestre"], freq="Q")
    if "D4L_CPI_META" not in b and "META_CMN" in b:
        b["D4L_CPI_META"] = 100 * np.log1p(b["META_CMN"] / 100)
    return v, b.set_index("trimestre")


def estimacao(base, focus12):
    """Estima a IS com medidas independentes do modelo.

    Hiato e hiato do câmbio real pelo filtro HP (λ = 1600); juro real ex ante
    de mercado (Selic − Focus 12 meses), com o neutro pela tendência HP. MQO com
    erros HAC (4 defasagens) e dummies de 2020T1–2021T2, para defasagens 0 a 2
    do juro e do câmbio.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral nas unidades do modelo.
    focus12 : pandas.Series
        Focus 12 meses, trimestral, %.

    Returns
    -------
    pandas.DataFrame
        Coeficientes, erros-padrão, n e R² por defasagem.
    """
    hp = lambda s: hpfilter(s.dropna(), 1600)[0].reindex(s.index)
    d = pd.DataFrame(index=base.index)
    d["gap"] = hp(base["L_GDP"])
    d["zgap"] = hp(base["L_Z"])
    rs = np.expm1(base["RS"] / 100) * 100
    r = 100 * np.log((1 + rs / 100) / (1 + focus12.reindex(base.index) / 100))
    d["rgap"] = hp(r)
    d["gap_rw"] = base["L_GDP_RW_GAP"]
    out = []
    for k in [0, 1, 2]:
        X = pd.DataFrame({"hiato(t-1)": d["gap"].shift(1), f"juro real(t-{k})": d["rgap"].shift(k),
                          f"câmbio real(t-{k})": d["zgap"].shift(k), "hiato EUA": d["gap_rw"]})
        for q in COVID:
            X[f"d{q}"] = (X.index == q).astype(float)
        X = sm.add_constant(X)
        df = pd.concat([d["gap"], X], axis=1).dropna()
        res = sm.OLS(df["gap"], df.drop(columns="gap")).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        p = res.params; e = res.bse
        out.append({"defasagem": k, "b1": p.iloc[1], "b1_ep": e.iloc[1],
                    "juro": p.iloc[2], "juro_ep": e.iloc[2], "câmbio": p.iloc[3], "câmbio_ep": e.iloc[3],
                    "EUA": p.iloc[4], "EUA_ep": e.iloc[4], "n": int(res.nobs), "R2": res.rsquared})
    return pd.DataFrame(out)


def variante(eq_is=None, params=None):
    """Resolve o modelo com uma IS ou parâmetros alternativos.

    Altera `qpm.modelo` temporariamente e restaura no fim.

    Parameters
    ----------
    eq_is : str, optional
        Equação IS alternativa, no formato de `qpm.modelo.EQUACOES`.
    params : dict, optional
        Parâmetros a trocar.

    Returns
    -------
    qpm.motor.Solucao
        Solução da variante.
    """
    eqs = list(M.EQUACOES); P0 = dict(M.PARAMETROS)
    try:
        if eq_is:
            i = [k for k, e in enumerate(M.EQUACOES) if e.startswith("L_GDP_GAP =")][0]
            M.EQUACOES[i] = eq_is
        M.PARAMETROS.update(params or {})
        sol = motor.resolver(motor.ler_modelo())
    finally:
        M.EQUACOES[:] = eqs; M.PARAMETROS.clear(); M.PARAMETROS.update(P0)
    return sol


def pseudo_oos(base, sol, origens, H=8, sem=(), obs=None):
    """Projeções pseudo-fora da amostra do PIB.

    Para cada origem, filtra com dados até ela (dados finais, não em tempo
    real) e projeta H trimestres.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    sol : qpm.motor.Solucao
        Solução do modelo.
    origens : list of pandas.Period
        Trimestres de origem.
    H : int, default 8
        Horizonte, em trimestres.
    sem : tuple of str, optional
        Observáveis ignoradas pelo filtro.
    obs : list of str, optional
        Observáveis (padrão: `qpm.modelo.OBSERVAVEIS`).

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo`` e ``prev`` (PIB em 4 trimestres, 100·Δ4 log).
    """
    m = sol.modelo
    obs = obs or M.OBSERVAVEIS
    Y = base.reindex(columns=obs).copy()
    for c in sem:
        Y[c] = np.nan
    Y = Y.to_numpy(float)
    ig = m.idx("D4L_GDP")
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        xs = motor.kalman(sol, Y[: t + 1], obs)
        X, _ = motor.projetar(sol, xs[-1], H)
        for h in range(1, H + 1):
            if t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h], "prev": X[h - 1, ig]})
    return pd.DataFrame(reg)


def ar1(base, origens, H=8):
    """Benchmark: AR(1) do crescimento trimestral do PIB, sem a COVID.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    origens : list of pandas.Period
        Origens.
    H : int, default 8
        Horizonte.

    Returns
    -------
    pandas.DataFrame
        Mesmo formato de `pseudo_oos`.
    """
    g = base["L_GDP"].diff()
    reg = []
    for o in origens:
        t = base.index.get_loc(o)
        s = g.iloc[1: t + 1]
        s = s[~s.index.isin(COVID)]
        y, x = s.values[1:], s.values[:-1]
        b = np.polyfit(x, y, 1)
        niv = base["L_GDP"].iloc[: t + 1].tolist()
        u = g.iloc[t]
        for h in range(1, H + 1):
            u = b[1] + b[0] * u
            niv.append(niv[-1] + u)
            if t + h < len(base):
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h], "prev": niv[-1] - niv[-5]})
    return pd.DataFrame(reg)


def rmse(reg, base):
    """RMSE por horizonte do PIB em 4 trimestres, sem alvos da COVID.

    Parameters
    ----------
    reg : pandas.DataFrame
        Saída de `pseudo_oos` ou `ar1`.
    base : pandas.DataFrame
        Base trimestral.

    Returns
    -------
    pandas.Series
        RMSE por horizonte, p.p.
    """
    real = (base["L_GDP"] - base["L_GDP"].shift(4))
    reg = reg.copy()
    reg["real"] = reg["alvo"].map(real)
    reg = reg[~reg["alvo"].isin(COVID) & ~reg["alvo"].isin(COVID + 4)]
    reg["e2"] = (reg["prev"] - reg["real"]) ** 2
    return reg.groupby("h")["e2"].mean() ** 0.5


def main():
    """Linha de comando: ``python -m analises.teste_curva_is --focus12m <csv>``."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--focus12m", required=True)
    a = ap.parse_args()
    v, base = ler_base()
    f = pd.read_csv(a.focus12m)
    focus12 = pd.Series(f.iloc[:, 1].values, index=pd.PeriodIndex(f.iloc[:, 0], freq="Q"))

    print(f"Vintage {v}\n\n1) IS estimada com medidas independentes (HP, juro de mercado)")
    pm = M.PARAMETROS   # lido da calibração em uso, nunca fixo no texto
    print(f"   Calibração em uso: b1 = {pm['b1']:.2f}; juro = −b2·b4 = {-pm['b2'] * pm['b4']:.2f}; "
          f"câmbio = +b2·(1−b4) = {pm['b2'] * (1 - pm['b4']):+.2f}; EUA = {pm['b3']:.2f}")
    print(estimacao(base, focus12).round(3).to_string(index=False))

    origens = [q for q in pd.period_range("2012Q4", "2024Q4", freq="Q")]
    V = {
        f"em uso (b2 = {M.PARAMETROS['b2']:.2f})": variante(),
        "b2 = 0,10": variante(params={"b2": 0.10}),
        "b2 = 0,30": variante(params={"b2": 0.30}),
        "b1 = 0,85": variante(params={"b1": 0.85}),
        "MCI defasado 1 tri": variante("L_GDP_GAP = b1*L_GDP_GAP{-1} - b2*MCI{-1} + b3*L_GDP_RW_GAP + SHK_L_GDP_GAP"),
    }
    tab = {"AR(1) do crescimento": rmse(ar1(base, origens), base)}
    for n, s in V.items():
        tab[n] = rmse(pseudo_oos(base, s, origens), base)
    t = pd.DataFrame(tab).T[[1, 2, 4, 6, 8]]
    t.columns = [f"h={h}" for h in t.columns]
    print("\n2) Pseudo-OOS do PIB em 4 trimestres, RMSE em p.p. (origens 2012T4–2024T4, sem alvos da COVID)")
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()

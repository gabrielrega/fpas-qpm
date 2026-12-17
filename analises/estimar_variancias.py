"""Estimação dos desvios-padrão dos choques pela verossimilhança do filtro.

Os parâmetros estruturais ficam fixos; só os desvios dos choques que movem
as observáveis do filtro univariado são estimados, por máxima verossimilhança
a posteriori (MAP): verossimilhança gaussiana pela decomposição dos erros de
previsão do filtro de Kalman, mais uma priori log-normal em torno da
calibração (desvio de `PRIORI_DP` no log), que evita soluções degeneradas
(o potencial absorvendo todo o ciclo, ou o contrário). Os choques de
desemprego e de utilização da capacidade não movem as observáveis e ficam
calibrados.

Também mede a calibração das faixas: para cada origem desde 2012, projeta o
modelo a partir do estado filtrado e conta quantos realizados caem dentro das
faixas de 70% e 90% (`qpm.leque`), com os desvios calibrados e estimados.

Uso: ``python -m analises.estimar_variancias [--base base.csv] [--priori 0.5]``
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from qpm import leque, motor
from qpm import modelo as M

PRIORI_DP = 0.25
"""Desvio-padrão da priori log-normal em torno da calibração (log do desvio do choque); 0,25 encolhe os choques mal identificados (tendências do câmbio real e juro neutro dos EUA) sem perder quase nada de verossimilhança frente a 0,5."""

CALIBRACAO = {
    "SHK_L_GDP_GAP": 0.70, "SHK_L_GDP_BAR": 0.30, "SHK_DLA_GDP_BAR": 0.30, "SHK_DLA_CPIX": 0.80,
    "SHK_DLA_CPIN": 4.00, "SHK_D4L_CPI_TAR": 0.10, "SHK_D4L_CPI_META": 0.10, "SHK_RS": 0.50, "SHK_PREM": 0.30, "SHK_DLA_Z_BAR": 0.50,
    "SHK_L_Z_BAR": 2.00, "SHK_L_Z": 4.00, "SHK_UNR_GAP": 0.34, "SHK_UNR_BAR": 0.40, "SHK_NUCI": 0.97,
    "SHK_NUCI_BAR": 0.30, "SHK_L_GDP_RW_GAP": 0.50, "SHK_DLA_CPI_RW": 1.50, "SHK_RS_RW": 0.30, "SHK_RR_RW_BAR": 0.15,
    "SHK_PRIM": 0.40, "SHK_DIV": 1.50, "SHK_E12": 0.50, "SHK_SPR_GAP": 0.80, "SHK_SPR_BAR": 0.30,
    "SHK_DLA_POIL": 63.0,
}
"""Calibração até a 1.8.0 (e, para os choques do bloco fiscal e do Focus 12 meses, a da 1.10.0; para os do spread de crédito, a da 1.11.0): centro da priori, fixo para a reestimação não andar sozinha."""
DESCARTE = 8
"""Trimestres iniciais fora da verossimilhança (o filtro parte de uma priori difusa)."""
FIXOS = ["SHK_UNR_GAP", "SHK_UNR_BAR", "SHK_NUCI", "SHK_NUCI_BAR", "SHK_D4L_CPI_META", "SHK_DLA_POIL"]
"""Choques que ficam calibrados: os que não movem as observáveis do filtro univariado, a mudança da meta do CMN (observada sem erro, rara e anunciada) e o do petróleo (estimado à parte pelo AR(1) do Brent, ADR 0056)."""


def verossimilhanca(sol, Y, observaveis, desvios, var_med=1e-4, var_inicial=1e4, descarte=DESCARTE):
    """Log-verossimilhança gaussiana do filtro de Kalman.

    Parameters
    ----------
    sol : qpm.motor.Solucao
        Forma reduzida.
    Y : numpy.ndarray
        Observáveis, T × k, trimestral, unidades do modelo (NaN onde falta).
    observaveis : list of str
        Nomes das colunas de `Y`.
    desvios : dict
        Desvio-padrão de cada choque.
    var_med, var_inicial : float
        Variância do erro de medida e da priori do estado inicial (as do
        filtro de produção, `motor.kalman`).
    descarte : int, default `DESCARTE`
        Trimestres iniciais fora da soma.

    Returns
    -------
    float
        Soma de ``−½·(log det S + v'·S⁻¹·v + k·log 2π)`` dos erros de previsão.
    """
    m = sol.modelo
    n = len(m.variaveis)
    H = np.zeros((len(observaveis), n))
    for j, v in enumerate(observaveis):
        H[j, m.idx(v)] = 1.0
    sig = np.array([desvios[s] for s in m.choques])
    QQ = sol.Q @ np.diag(sig**2) @ sol.Q.T
    x = np.zeros(n); Pv = np.eye(n) * var_inicial
    ll = 0.0
    for t in range(Y.shape[0]):
        x = sol.c + sol.P @ x
        Pv = sol.P @ Pv @ sol.P.T + QQ
        ok = ~np.isnan(Y[t])
        if ok.any():
            Ht = H[ok]
            v = Y[t, ok] - Ht @ x
            S = Ht @ Pv @ Ht.T + np.eye(ok.sum()) * var_med
            if t >= descarte:
                sgn, ld = np.linalg.slogdet(S)
                ll += -0.5 * (ld + v @ np.linalg.solve(S, v) + ok.sum() * np.log(2 * np.pi))
            K = np.linalg.solve(S, Ht @ Pv).T
            x = x + K @ v
            IKH = np.eye(n) - K @ Ht
            Pv = IKH @ Pv @ IKH.T + K @ (np.eye(ok.sum()) * var_med) @ K.T
        Pv = (Pv + Pv.T) / 2
    return float(ll)


def estimar(base, priori=PRIORI_DP, fixos=FIXOS):
    """Desvios dos choques por máxima verossimilhança a posteriori.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral da vintage (unidades do modelo).
    priori : float, default `PRIORI_DP`
        Desvio da priori log-normal em torno da calibração; ``None`` dá máxima
        verossimilhança pura.
    fixos : list of str, default `FIXOS`
        Choques mantidos na calibração.

    Returns
    -------
    dict
        ``desvios`` (estimados, todos os choques), ``ll_calibrado`` (com
        `CALIBRACAO`) e ``ll_estimado`` (log-verossimilhança), ``convergiu`` e
        ``livres``.
    """
    sol = motor.resolver(motor.ler_modelo())
    Y = base[M.OBSERVAVEIS].to_numpy(float)
    livres = [s for s in sol.modelo.choques if s not in fixos]
    cal = np.log([CALIBRACAO[s] for s in livres])

    def obj(th):
        d = dict(CALIBRACAO, **dict(zip(livres, np.exp(th))))
        pen = 0.0 if priori is None else 0.5 * np.sum(((th - cal) / priori) ** 2)
        return -verossimilhanca(sol, Y, M.OBSERVAVEIS, d) + pen

    r = minimize(obj, cal, method="L-BFGS-B", options={"maxiter": 500})
    d = dict(CALIBRACAO, **{s: float(v) for s, v in zip(livres, np.exp(r.x))})
    return {"desvios": d, "ll_calibrado": verossimilhanca(sol, Y, M.OBSERVAVEIS, CALIBRACAO),
            "ll_estimado": verossimilhanca(sol, Y, M.OBSERVAVEIS, d), "convergiu": bool(r.success), "livres": livres}


def cobertura(base, desvios, inicio="2012Q1", h=4, variaveis=("D4L_CPI", "RS", "L_GDP_GAP", "D4L_GDP")):
    """Fração dos realizados dentro das faixas do leque, `h` trimestres à frente.

    Para cada origem, filtra até ela, projeta sem tunes e compara com o
    estado suavizado da amostra toda (o "realizado" do modelo para o hiato;
    observado para as demais), sem alvos em 2020–21.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    desvios : dict
        Desvios dos choques usados no filtro e no leque.
    inicio : str, default "2012Q1"
        Primeira origem.
    h : int, default 4
        Horizonte, em trimestres.
    variaveis : tuple of str
        Variáveis avaliadas.

    Returns
    -------
    dict
        ``{var: {"70": fração, "90": fração, "n": origens}}``.
    """
    sol = motor.resolver(motor.ler_modelo())
    m = sol.modelo
    Y = base[M.OBSERVAVEIS].to_numpy(float)
    xs_tot = motor.kalman(sol, Y, M.OBSERVAVEIS, desvios=desvios)
    idx = base.index
    dentro = {v: {"70": [], "90": []} for v in variaveis}
    for i, o in enumerate(idx):
        if o < pd.Period(inicio, freq="Q") or i + h >= len(idx):
            continue
        alvo = idx[i + h]
        if pd.Period("2020Q1", freq="Q") <= alvo <= pd.Period("2021Q4", freq="Q"):
            continue
        xs, P0 = motor.kalman(sol, Y[:i + 1], M.OBSERVAVEIS, desvios=desvios, cov_final=True)
        X, _ = motor.projetar(sol, xs[-1], h)
        Sig = leque.covariancias(sol, P0, h, desvios)
        for v in variaveis:
            j = m.idx(v)
            dp = np.sqrt(Sig[h - 1, j, j])
            real = xs_tot[i + h, j]
            for n_ in ("70", "90"):
                dentro[v][n_].append(abs(real - X[h - 1, j]) <= leque.NIVEIS[int(n_)] * dp)
    return {v: {n_: round(float(np.mean(d[n_])), 3) for n_ in ("70", "90")} | {"n": len(d["70"])} for v, d in dentro.items()}


def main(argv=None):
    """Estima os desvios, compara verossimilhança e cobertura e imprime o resultado.

    Parameters
    ----------
    argv : list of str, optional
        ``--base`` (CSV da base; padrão, a última vintage) e ``--priori``.

    Returns
    -------
    int
        Código de saída.
    """
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default=None)
    ap.add_argument("--priori", type=float, default=PRIORI_DP)
    a = ap.parse_args(argv)
    if a.base is None:
        from pathlib import Path
        from qpm import chave_vintage
        vs = sorted((p for p in Path("vintages").iterdir() if (p / "base.csv").exists()), key=lambda p: chave_vintage(p.name))
        a.base = vs[-1] / "base.csv"
    base = pd.read_csv(a.base, index_col=0)
    base.index = pd.PeriodIndex(base.index, freq="Q")
    r = estimar(base, a.priori if a.priori > 0 else None)
    tab = pd.DataFrame({"calibrado": CALIBRACAO, "em uso": M.CHOQUES, "estimado agora": r["desvios"]}).round(3)
    print(tab.to_string())
    print(json.dumps({k: r[k] for k in ("ll_calibrado", "ll_estimado", "convergiu")}, indent=1))
    print("cobertura calibrado:", cobertura(base, CALIBRACAO))
    print("cobertura em uso:", cobertura(base, M.CHOQUES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

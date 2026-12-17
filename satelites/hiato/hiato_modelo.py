"""Modelo do satélite de conjunto de estimativas do hiato do produto.

Cinco medidas do hiato (%), todas a partir da base trimestral da vintage mais
recente do QPM:

* **QPM**: o filtro do modelo com as observáveis de produção
  (`qpm.modelo.OBSERVAVEIS`);
* **QPM multivariado**: o mesmo filtro com desemprego e utilização da
  capacidade observados (`qpm.modelo.OBSERVAVEIS_MV`, ADR 0012);
* **HP**: filtro de Hodrick-Prescott (λ = 1.600) no log do PIB;
* **Utilização da capacidade**: desvio da NUCI (FGV) da média, na escala do
  hiato pela regressão no hiato HP;
* **Desemprego**: desvio da desocupação da tendência HP, na escala do hiato
  pela regressão no hiato HP (Okun).

A avaliação mede, para cada medida calculada só com os dados até cada origem
(na hora), o erro ao prever a variação do núcleo da inflação nos 4 trimestres
seguintes, contra a média histórica dessa variação, e a revisão entre a
medida na hora e a final.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MEDIDAS = {"qpm": "QPM", "qpm_mv": "QPM multivariado", "hp": "Filtro HP", "nuci": "Utilização da capacidade",
           "desemprego": "Desemprego (Okun)"}
"""Medidas: chave → nome."""

LAMBDA = 1600
"""Suavização do filtro HP (trimestral)."""

INICIO_OOS = "2010Q4"
"""Primeira origem da avaliação."""

COVID = ("2020Q1", "2021Q4")
"""Trimestres fora da avaliação (origem ou alvo)."""


def ler_base(arq):
    """Base trimestral de uma vintage.

    Parameters
    ----------
    arq : pathlib.Path
        ``vintages/<v>/base.csv``.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral (``PeriodIndex``); usa ``L_GDP`` (100·log do PIB),
        ``UNR`` (desocupação dessazonalizada, %), ``NUCI`` (%), ``DLA_CPIX``
        (núcleo, tri anualizado, %) e as observáveis do QPM.
    """
    b = pd.read_csv(arq, index_col=0)
    b.index = pd.PeriodIndex(b.index.astype(str), freq="Q")
    return b


def hp(y, lam=LAMBDA):
    """Tendência do filtro HP (bilateral).

    Parameters
    ----------
    y : array_like
        Série sem lacunas.
    lam : float, default `LAMBDA`
        Suavização.

    Returns
    -------
    numpy.ndarray
        Tendência, na unidade de `y`.
    """
    y = np.asarray(y, float)
    n = len(y)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = [1, -2, 1]
    return np.linalg.solve(np.eye(n) + lam * D.T @ D, y)


def medidas(b, sol=None, ate=None):
    """As cinco medidas do hiato com os dados até `ate`.

    Parameters
    ----------
    b : pandas.DataFrame
        Saída de `ler_base`.
    sol : qpm.motor.Solucao, optional
        Solução do QPM (resolvida se não vier).
    ate : pandas.Period, optional
        Último trimestre usado (padrão, o último com PIB).

    Returns
    -------
    pandas.DataFrame
        Índice trimestral até `ate`, uma coluna por medida de `MEDIDAS`, %.
    """
    from qpm import modelo as M
    from qpm import motor

    sol = sol or motor.resolver(motor.ler_modelo())
    ate = ate or b["L_GDP"].dropna().index[-1]
    d = b.loc[:ate]
    ig = sol.modelo.idx("L_GDP_GAP")
    out = pd.DataFrame(index=d.index)
    for k, obs in (("qpm", M.OBSERVAVEIS), ("qpm_mv", M.OBSERVAVEIS_MV)):
        out[k] = motor.kalman(sol, d.reindex(columns=obs).to_numpy(float), obs)[:, ig]
    y = d["L_GDP"].dropna()
    out["hp"] = pd.Series(y.values - hp(y.values), index=y.index)
    nu = d["NUCI"].dropna()
    z = (nu - nu.mean()).reindex(out.index)
    ok = z.notna() & out["hp"].notna()
    out["nuci"] = z * float(np.polyfit(z[ok], out["hp"][ok], 1)[0])
    u = d["UNR"].dropna()
    ug = pd.Series(u.values - hp(u.values), index=u.index).reindex(out.index)
    ok = ug.notna() & out["hp"].notna()
    out["desemprego"] = ug * float(np.polyfit(ug[ok], out["hp"][ok], 1)[0])
    return out[list(MEDIDAS)]


def _covid(q):
    return pd.Period(COVID[0], freq="Q") <= q <= pd.Period(COVID[1], freq="Q")


def avaliar(b, sol=None, inicio=INICIO_OOS):
    """Hiato na hora: previsão do núcleo e revisão, por medida.

    Em cada origem ``t``, calcula as medidas só com os dados até ``t`` e
    estima, com os alvos já conhecidos em ``t``, a regressão da variação do
    núcleo em 4 trimestres (``π4_{s+4} − π4_s``, núcleo em 12 meses
    aproximado pela média de 4 trimestres) no hiato na hora de ``s``; prevê
    para ``t``. Referência: a média histórica da variação.

    Parameters
    ----------
    b : pandas.DataFrame
        Saída de `ler_base`.
    sol : qpm.motor.Solucao, optional
        Solução do QPM.
    inicio : str, default `INICIO_OOS`
        Primeira origem.

    Returns
    -------
    dict
        ``tabela``: linhas (medida, RMSE, RMSE da média, p de
        Diebold-Mariano, revisão RMS na hora contra a final, correlação
        com a final, origens); ``na_hora`` (DataFrame das medidas na hora).
    """
    from fpas import avaliacao as fav
    from qpm import motor

    sol = sol or motor.resolver(motor.ler_modelo())
    ult = b["L_GDP"].dropna().index[-1]
    final = medidas(b, sol)
    pi4 = b["DLA_CPIX"].rolling(4).mean()
    alvo = pi4.shift(-4) - pi4
    origens = [o for o in pd.period_range(pd.Period(inicio, freq="Q") - 12, ult, freq="Q") if not _covid(o)]
    hora = pd.DataFrame({o: medidas(b, sol, o).loc[o] for o in origens}).T
    lin = []
    for k in MEDIDAS:
        E, R, rev = [], [], []
        for t in hora.index:
            if t < pd.Period(inicio, freq="Q"):
                continue
            rev.append(hora.loc[t, k] - final.loc[t, k])
            if not np.isfinite(alvo.get(t, np.nan)) or _covid(t + 4):
                continue
            tr = [s for s in hora.index if s + 4 <= t and np.isfinite(alvo.get(s, np.nan)) and not _covid(s + 4)]
            if len(tr) < 12:
                continue
            x = hora.loc[tr, k].to_numpy(float)
            y = alvo.loc[tr].to_numpy(float)
            bb = np.polyfit(x, y, 1)
            E.append(bb[0] * hora.loc[t, k] + bb[1] - alvo[t])
            R.append(y.mean() - alvo[t])
        dm = fav.diebold_mariano(E, R, 4)
        rv = np.array(rev, float)
        lin.append([MEDIDAS[k], fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"],
                    round(float(np.sqrt(np.mean(rv ** 2))), 3),
                    round(float(np.corrcoef(hora.loc[hora.index >= pd.Period(inicio, freq="Q"), k],
                                            final.loc[hora.index[hora.index >= pd.Period(inicio, freq="Q")], k])[0, 1]), 3),
                    len(E)])
    return {"tabela": lin, "na_hora": hora}

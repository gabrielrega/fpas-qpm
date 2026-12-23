"""Versões rápidas da solução do modelo e da verossimilhança, para estimar muitas vezes.

Dão os mesmos números de `qpm.motor.resolver` e de
`analises.estimar_variancias.verossimilhanca` (testado em
`tests/test_estimacao.py`), em uma fração do tempo: redução cíclica no lugar da
iteração no tempo e filtro só com os estados que importam. A produção segue com
`qpm.motor`.
"""
from __future__ import annotations

import numpy as np

from qpm import motor


def resolver(m, tol=1e-13, maxit=60):
    """Forma reduzida ``x(t) = c + P·x(t−1) + Q·e(t)`` por redução cíclica.

    Parameters
    ----------
    m : qpm.motor.Modelo
        Forma estrutural: ``A·x(t+1) + B·x(t) + C·x(t−1) + D·e(t) + k = 0``.
    tol : float
        Tolerância na norma dos blocos fora da diagonal.
    maxit : int
        Iterações.

    Returns
    -------
    qpm.motor.Solucao

    Raises
    ------
    RuntimeError
        Se não convergir, se o resíduo for grande ou se a solução for instável.
    """
    n = len(m.variaveis)
    A0, A1, A2 = m.C.copy(), m.B.copy(), m.A.copy()
    Ah = m.B.copy()
    for _ in range(maxit):
        X = np.linalg.solve(A1, np.hstack([A0, A2]))
        X0, X2 = X[:, :n], X[:, n:]
        a02, a20 = A0 @ X2, A2 @ X0
        A1 = A1 - a02 - a20
        Ah = Ah - a20
        A0, A2 = -A0 @ X0, -A2 @ X2
        if not np.isfinite(A1).all():
            raise RuntimeError("redução cíclica divergiu")
        if np.abs(A0).sum() < tol or np.abs(A2).sum() < tol:
            break
    else:
        raise RuntimeError("redução cíclica não convergiu")
    P = -np.linalg.solve(Ah, m.C)
    # as raízes unitárias das tendências tiram precisão da redução: duas voltas da
    # iteração de `motor.resolver` a recuperam
    for _ in range(2):
        P = -np.linalg.solve(m.B + m.A @ P, m.C)
    if np.abs(m.A @ P @ P + m.B @ P + m.C).max() > 1e-7 or np.abs(np.linalg.eigvals(P)).max() > 1 + 1e-5:
        raise RuntimeError("sem solução estável única")
    P[np.abs(P) < 1e-13] = 0.0
    G = m.A @ P + m.B
    Q = -np.linalg.solve(G, m.D)
    c = -np.linalg.solve(G + m.A, m.k)
    return motor.Solucao(m, c, P, Q, -np.linalg.solve(G, m.A))


def verossimilhanca(sol, Y, observaveis, desvios, var_med=1e-4, var_inicial=1e4, descarte=8):
    """Log-verossimilhança do filtro de Kalman, só com os estados relevantes.

    Parameters
    ----------
    sol : qpm.motor.Solucao
        Forma reduzida.
    Y : numpy.ndarray
        Observáveis, T × k (NaN onde falta).
    observaveis : list of str
        Colunas de `Y`.
    desvios : dict
        Desvio-padrão de cada choque.
    var_med, var_inicial : float
        Variância do erro de medida e da priori do estado inicial.
    descarte : int
        Trimestres iniciais fora da soma.

    Returns
    -------
    float
    """
    m = sol.modelo
    obs = [m.idx(v) for v in observaveis]
    S = sorted(set(np.flatnonzero(np.abs(sol.P).max(axis=0) > 0)) | set(obs))
    P, c = sol.P[np.ix_(S, S)], sol.c[S]
    Q = sol.Q[S] * np.array([desvios[s] for s in m.choques])
    QQ = Q @ Q.T
    oi = np.array([S.index(j) for j in obs])
    x, Pv, ll = np.zeros(len(S)), np.eye(len(S)) * var_inicial, 0.0
    for t in range(Y.shape[0]):
        x = c + P @ x
        Pv = P @ Pv @ P.T + QQ
        ok = ~np.isnan(Y[t])
        if ok.any():
            i = oi[ok]
            v = Y[t, ok] - x[i]
            PH = Pv[:, i]
            F = PH[i] + np.eye(len(i)) * var_med
            L = np.linalg.cholesky((F + F.T) / 2)
            u = np.linalg.solve(L, np.column_stack([v, PH.T]))
            if t >= descarte:
                ll += -0.5 * (2 * np.log(np.diag(L)).sum() + u[:, 0] @ u[:, 0] + len(i) * np.log(2 * np.pi))
            x = x + u[:, 1:].T @ u[:, 0]
            Pv = Pv - u[:, 1:].T @ u[:, 1:]
        Pv = (Pv + Pv.T) / 2
    return float(ll)

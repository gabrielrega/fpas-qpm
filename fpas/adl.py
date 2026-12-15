"""Sistemas de equações com defasagens distribuídas (ADL), trimestrais.

Base comum dos satélites de inflação por grupo: cada equação explica uma
série por uma constante, defasagens dela mesma e defasagens de outras séries
(exógenas ou de equações anteriores do sistema). A projeção resolve as
equações em ordem, trimestre a trimestre; as exógenas futuras seguem uma
regra por série. A avaliação pseudo-fora da amostra reestima tudo a cada
origem (janela expansiva).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _regressores(eq, dados, t):
    """Linha de regressores da equação `eq` no trimestre de posição `t`."""
    lin = [1.0]
    lin += [dados[eq["y"]].iloc[t - k] for k in range(1, eq.get("lags_y", 1) + 1)]
    for x, lags in eq.get("x", {}).items():
        lin += [dados[x].iloc[t - k] for k in lags]
    return lin


def estimar(sistema, dados: pd.DataFrame, fora=None):
    """Estima cada equação por mínimos quadrados.

    Parameters
    ----------
    sistema : list of dict
        Equações, em ordem: ``{"y": série, "lags_y": int, "x": {série:
        [defasagens]}}`` (defasagem 0 = mesmo trimestre).
    dados : pandas.DataFrame
        Séries trimestrais (índice ``Period``), nas unidades das equações.
    fora : callable, optional
        Recebe o índice e devolve uma máscara de trimestres excluídos (COVID).

    Returns
    -------
    dict
        Por série explicada: ``coef`` (vetor), ``dp`` (desvio do resíduo) e
        ``n``.
    """
    out = {}
    excl = fora(dados.index) if fora else np.zeros(len(dados), bool)
    for eq in sistema:
        lmax = max([eq.get("lags_y", 1)] + [max(l) for l in eq.get("x", {}).values()] + [0])
        X, y = [], []
        for t in range(lmax, len(dados)):
            if excl[t]:
                continue
            lin = _regressores(eq, dados, t)
            if np.all(np.isfinite(lin)) and np.isfinite(dados[eq["y"]].iloc[t]):
                X.append(lin); y.append(dados[eq["y"]].iloc[t])
        X, y = np.array(X), np.array(y)
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        out[eq["y"]] = {"coef": b, "dp": float(np.std(y - X @ b, ddof=X.shape[1])), "n": len(y)}
    return out


def projetar(sistema, coef, dados: pd.DataFrame, h: int, futuros=None, regras=None):
    """Projeta o sistema `h` trimestres à frente.

    Parameters
    ----------
    sistema : list of dict
        Equações (ver `estimar`), na ordem de solução.
    coef : dict
        Saída de `estimar`.
    dados : pandas.DataFrame
        Histórico até a origem (índice ``Period``).
    h : int
        Horizonte, em trimestres.
    futuros : pandas.DataFrame, optional
        Valores futuros dados para exógenas (índice ``Period``); têm
        prioridade sobre as regras.
    regras : dict, optional
        Regra por exógena sem valor futuro: ``"ultimo"`` (repete o último
        valor), ``"zero"`` (zero, para variações de séries em passeio
        aleatório) ou ``"media"`` (média dos últimos 8 trimestres). Padrão:
        ``"ultimo"``.

    Returns
    -------
    pandas.DataFrame
        `h` trimestres projetados, todas as colunas de `dados`.
    """
    regras = regras or {}
    endog = [eq["y"] for eq in sistema]
    d = dados.copy()
    for _ in range(h):
        q = d.index[-1] + 1
        lin = {}
        for c in d.columns:
            if c in endog:
                lin[c] = np.nan
            elif futuros is not None and c in futuros and q in futuros.index and np.isfinite(futuros.at[q, c]):
                lin[c] = float(futuros.at[q, c])
            else:
                r = regras.get(c, "ultimo")
                s = d[c].dropna()
                lin[c] = 0.0 if r == "zero" else float(s.iloc[-8:].mean()) if r == "media" else float(s.iloc[-1])
        d.loc[q] = lin
        t = len(d) - 1
        for eq in sistema:
            d.iloc[t, d.columns.get_loc(eq["y"])] = float(np.dot(coef[eq["y"]]["coef"], _regressores(eq, d, t)))
    return d.iloc[len(dados):]


def avaliar(sistema, dados: pd.DataFrame, alvos, inicio, horizontes=(1, 2, 4), fora=None, regras=None, combinar=None):
    """Avaliação pseudo-fora da amostra (janela expansiva).

    Parameters
    ----------
    sistema : list of dict
        Equações.
    dados : pandas.DataFrame
        Histórico completo.
    alvos : list of str
        Séries avaliadas.
    inicio : str
        Primeira origem (``"2012Q4"``).
    horizontes : tuple of int, default (1, 2, 4)
        Horizontes, em trimestres.
    fora : callable, optional
        Máscara de trimestres excluídos da estimação e dos alvos.
    regras : dict, optional
        Regras das exógenas futuras (ver `projetar`).
    combinar : callable, optional
        Recebe um DataFrame (histórico ou projeção) e devolve uma série
        combinada avaliada como alvo ``"combinado"``.

    Returns
    -------
    dict
        ``{alvo: {h: {"modelo", "ar1", "n"}}}``: RMSE do sistema e de um
        AR(1) de cada alvo, mesmas unidades.
    """
    excl = fora(dados.index) if fora else np.zeros(len(dados), bool)
    ar = [{"y": a, "lags_y": 1} for a in alvos]
    err = {a: {h: {"modelo": [], "ar1": []} for h in horizontes} for a in alvos + (["combinado"] if combinar else [])}
    for i, o in enumerate(dados.index):
        if o < pd.Period(inicio, freq="Q") or i + 1 >= len(dados):
            continue
        hist = dados.iloc[:i + 1]
        c = estimar(sistema, hist, fora); c0 = estimar(ar, hist, fora)
        hmax = max(horizontes)
        p = projetar(sistema, c, hist, hmax, regras=regras)
        p0 = projetar(ar, c0, hist[alvos], hmax)
        for hz in horizontes:
            if i + hz >= len(dados) or excl[i + hz]:
                continue
            real = dados.iloc[i + hz]
            for a in alvos:
                err[a][hz]["modelo"].append(real[a] - p[a].iloc[hz - 1])
                err[a][hz]["ar1"].append(real[a] - p0[a].iloc[hz - 1])
            if combinar:
                r = float(combinar(dados.iloc[[i + hz]]).iloc[0])
                err["combinado"][hz]["modelo"].append(r - float(combinar(p.iloc[[hz - 1]]).iloc[0]))
                err["combinado"][hz]["ar1"].append(r - float(combinar(p0.iloc[[hz - 1]]).iloc[0]))
    rm = lambda e: round(float(np.sqrt(np.mean(np.square(e)))), 3) if e else None
    return {a: {hz: {"modelo": rm(v["modelo"]), "ar1": rm(v["ar1"]), "n": len(v["modelo"])} for hz, v in d.items()} for a, d in err.items()}

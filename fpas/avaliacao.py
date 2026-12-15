"""Avaliação fora da amostra no formato comum dos satélites.

Todo satélite de previsão compara os próprios erros com os de referências
simples (sazonal ingênuo, AR, passeio aleatório, Focus) por horizonte, com e
sem a COVID, e publica o resultado no mesmo formato (`resumo`).
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

COVID = ("2020-01-01", "2021-12-31")
"""Período excluído na avaliação "ex-COVID" (datas dos alvos)."""


def metricas(erros):
    """Métricas de erro de previsão.

    Parameters
    ----------
    erros : array_like
        Erros (previsto − realizado), na unidade da variável avaliada
        (p.p. por mês, p.p. de QoQ, etc.).

    Returns
    -------
    dict
        ``rmse``, ``mae``, ``vies`` (média do erro) e ``n``. Valores ``None``
        quando não há erros válidos.
    """
    e = np.asarray(erros, float)
    e = e[np.isfinite(e)]
    if not len(e):
        return {"rmse": None, "mae": None, "vies": None, "n": 0}
    return {"rmse": round(float(np.sqrt(np.mean(e ** 2))), 4), "mae": round(float(np.mean(np.abs(e))), 4),
            "vies": round(float(np.mean(e)), 4), "n": int(len(e))}


def diebold_mariano(e_modelo, e_ref, h=1):
    """Teste de Diebold-Mariano com a correção de Harvey, Leybourne e Newbold.

    Perda quadrática; H0: mesma acurácia.

    Parameters
    ----------
    e_modelo, e_ref : array_like
        Erros do modelo e da referência, alinhados, na mesma unidade.
    h : int, default 1
        Horizonte (número de períodos à frente).

    Returns
    -------
    dict or None
        ``estat`` (negativa: o modelo erra menos), ``p`` (bicaudal) e ``n``;
        ``None`` se houver menos de 8 pares ou variância não positiva.
    """
    a, b = np.asarray(e_modelo, float), np.asarray(e_ref, float)
    ok = np.isfinite(a) & np.isfinite(b)
    d = a[ok] ** 2 - b[ok] ** 2
    n = len(d)
    if n < 8:
        return None
    dbar = d.mean()
    gamma = [np.sum((d[k:] - dbar) * (d[:n - k] - dbar)) / n for k in range(h)]
    var = (gamma[0] + 2 * sum(gamma[1:])) / n
    if var <= 0:
        return None
    dm = dbar / math.sqrt(var)
    hln = dm * math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    p = 2 * stats.t.cdf(-abs(hln), df=n - 1)
    return {"estat": round(float(hln), 3), "p": round(float(p), 4), "n": n}


def resumo(criterio, status, linhas, colunas, unidade, nota=""):
    """Avaliação no formato comum, pronta para o painel e o relatório.

    Parameters
    ----------
    criterio : str
        Critério de aprovação, em uma frase.
    status : {"passa", "nao_passa", "premissa"}
        Situação do satélite no critério; ``"premissa"`` para trajetórias de
        fontes oficiais sem teste fora da amostra.
    linhas : list of list
        Linhas da tabela de avaliação (por exemplo, horizonte e RMSE de cada
        modelo e referência).
    colunas : list of str
        Cabeçalhos da tabela.
    unidade : str
        Unidade dos erros na tabela.
    nota : str, optional
        Observações (amostra, exclusões, vantagem de informação).

    Returns
    -------
    dict
        ``{"status", "aprovado", "criterio", "tabela"}``, com ``aprovado``
        ``True``/``False`` ou ``None`` (premissa).
    """
    if status not in ("passa", "nao_passa", "premissa"):
        raise ValueError(f"status inválido: {status}")
    return {"status": status, "aprovado": None if status == "premissa" else status == "passa",
            "criterio": criterio,
            "tabela": {"titulo": "Avaliação fora da amostra", "colunas": colunas, "linhas": linhas,
                       "nota": nota, "unidade": unidade}}

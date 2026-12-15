"""Desemprego pela lei de Okun, a partir do hiato projetado pelo QPM.

O QPM tem a lei de Okun nas equações, mas o desemprego está fora do filtro
([ADR 0012](../../adr/0012-filtro-univariado.md)) e a projeção dele não parte
do dado. Este bloco a jusante usa a mesma equação e os mesmos parâmetros
(``tau1``, ``tau2``):

``hiato_u(t) = tau1·hiato_u(t−1) + tau2·hiato(t)`` e ``u(t) = NAIRU − hiato_u(t)``.

O hiato do desemprego do histórico sai da recursão sobre o hiato do produto
filtrado, desde o primeiro trimestre com desemprego; a NAIRU é ``u + hiato_u``
no último trimestre observado e fica constante na projeção.
Assim, a projeção parte do último desemprego observado e se move com o hiato
da casa (ou da base).

Bloco a jusante: não volta para a projeção
([ADR 0022](../../adr/0022-blocos-a-jusante.md)).
"""
from __future__ import annotations

import numpy as np

from qpm import modelo as M


def insumos(trimestres, unr, hiato, n_media=1, guardar=8):
    """Hiato do desemprego e NAIRU no último trimestre.

    Parameters
    ----------
    trimestres : list of str
        Trimestres do histórico.
    unr : list of float
        Taxa de desocupação dessazonalizada, %, trimestral, alinhada (``None``
        ou NaN onde falta).
    hiato : list of float
        Hiato do produto filtrado, %, alinhado.
    n_media : int, default 1
        Trimestres na média da NAIRU. Com 1, a projeção parte exatamente do
        último desemprego observado.
    guardar : int, default 8
        Trimestres de desemprego observado a guardar (para as médias anuais).

    Returns
    -------
    dict
        ``trimestres`` e ``unr`` (observado, últimos `guardar`), ``ultimo``
        (último trimestre com desemprego), ``gap_final`` (hiato do desemprego
        no último trimestre do histórico, p.p.), ``nairu`` (%), ``tau1`` e
        ``tau2``.
    """
    t1, t2 = M.PARAMETROS["tau1"], M.PARAMETROS["tau2"]
    u = np.array([np.nan if x is None else float(x) for x in unr])
    h = np.array([0.0 if x is None else float(x) for x in hiato])
    ok = np.where(np.isfinite(u))[0]
    i0, i1 = int(ok[0]), int(ok[-1])
    gap = np.zeros(len(u))
    for t in range(i0 + 1, len(u)):
        gap[t] = t1 * gap[t - 1] + t2 * h[t]
    nairu = float(np.mean([u[t] + gap[t] for t in ok[-n_media:]]))
    obs = [t for t in ok if t > len(u) - 1 - guardar]
    return {"trimestres": [trimestres[t] for t in obs], "unr": [round(float(u[t]), 4) for t in obs],
            "ultimo": trimestres[i1], "gap_final": round(float(gap[-1]), 6),
            "faltam": [trimestres[t] for t in range(i1 + 1, len(u))],
            "unr_faltam": [round(nairu - float(gap[t]), 4) for t in range(i1 + 1, len(u))],
            "nairu": round(nairu, 4), "tau1": t1, "tau2": t2}


def projetar(ins: dict, trimestres_proj, hiato_proj):
    """Desemprego trimestral e anual na projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_proj : list of str
        Trimestres projetados.
    hiato_proj : list of float
        Hiato do produto projetado (base ou casa), %, alinhado.

    Returns
    -------
    dict
        ``trimestral`` (``{trimestres, unr}``, %, inclusive os trimestres do
        histórico ainda sem dado) e ``anual`` (lista de ``{ano, media, t4}``:
        média do ano e do 4º trimestre, %, para os anos com algum trimestre
        projetado e os quatro trimestres disponíveis).
    """
    gap = ins["gap_final"]
    tri = list(ins["faltam"]); val = list(ins["unr_faltam"])
    for q, h in zip(trimestres_proj, hiato_proj):
        gap = ins["tau1"] * gap + ins["tau2"] * float(h)
        tri.append(q); val.append(round(ins["nairu"] - gap, 4))
    todos = dict(zip(ins["trimestres"], ins["unr"]))
    todos.update(zip(tri, val))
    anos = sorted({int(q[:4]) for q in tri})
    anual = []
    for a in anos:
        qs = [f"{a}Q{k}" for k in range(1, 5)]
        if all(q in todos for q in qs):
            anual.append({"ano": a, "media": round(float(np.mean([todos[q] for q in qs])), 2), "t4": round(todos[qs[3]], 2)})
    return {"trimestral": {"trimestres": tri, "unr": val}, "anual": anual}

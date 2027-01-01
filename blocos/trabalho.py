"""Desemprego pela lei de Okun, a partir do hiato projetado pelo QPM.

O QPM observa o desemprego no filtro desde a 1.40.0
([ADR 0084](../../adr/0084-potencial-pela-funcao-de-producao.md)). Este bloco a
jusante usa a mesma lei de Okun (``tau1``, ``tau2``), mas parte do último dado e
do satélite de trabalho, e a NAIRU daqui é a implícita nessa recursão, não o
desemprego neutro do filtro (``UNR_BAR``):

``hiato_u(t) = tau1·hiato_u(t−1) + tau2·hiato(t)`` e ``u(t) = NAIRU − hiato_u(t)``.

O hiato do desemprego do histórico sai da recursão sobre o hiato do produto
filtrado, desde o primeiro trimestre com desemprego; a NAIRU é ``u + hiato_u``
no último trimestre observado e fica constante na projeção.
Assim, a projeção parte do último desemprego observado e se move com o hiato
da casa (ou da base).

Nos primeiros trimestres, o bloco usa a projeção do satélite de mercado de
trabalho (`satelites.trabalho`, PNAD com o Novo Caged), que erra bem menos
que o passeio aleatório em até 6 meses: as variações trimestrais do satélite
são somadas ao último desemprego da base (as duas dessazonalizações diferem
pouco no nível), por até `N_SATELITE` trimestres depois do último dado. Daí em
diante, a lei de Okun continua do hiato do desemprego implícito no fim desse
trecho ([ADR 0030](../../adr/0030-desemprego-com-o-satelite-de-trabalho.md)).

Bloco a jusante: não volta para a projeção
([ADR 0022](../../adr/0022-blocos-a-jusante.md)).
"""
from __future__ import annotations

import numpy as np

from qpm import modelo as M

N_SATELITE = 2
"""Trimestres depois do último desemprego observado em que vale a projeção do satélite de trabalho."""


def insumos(trimestres, unr, hiato, n_media=1, guardar=8, satelite=None, n_satelite=N_SATELITE):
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
    satelite : dict, optional
        Desocupação média por trimestre do satélite de trabalho
        (``{"2026Q4": 5.42, ...}``, %, dessazonalizada), com o último
        trimestre observado e os projetados.
    n_satelite : int, default `N_SATELITE`
        Trimestres depois do último dado em que vale o satélite.

    Returns
    -------
    dict
        ``trimestres`` e ``unr`` (observado, últimos `guardar`), ``ultimo``
        (último trimestre com desemprego), ``gap_final`` (hiato do desemprego
        no último trimestre do histórico, p.p.), ``nairu`` (%), ``tau1`` e
        ``tau2``. Com o satélite: ``satelite`` (``{trimestre: desocupação}``
        dos trimestres cobertos por ele, já emendados no nível da base,
        inclusive os do histórico ainda sem dado).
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
    sat = {}
    q_obs = trimestres[i1]
    if satelite and q_obs in satelite:
        import pandas as pd
        p0 = pd.Period(q_obs, freq="Q")
        for k in range(1, n_satelite + 1):
            q = str(p0 + k)
            if q in satelite:
                sat[q] = round(float(u[i1]) + float(satelite[q]) - float(satelite[q_obs]), 4)
    faltam = [trimestres[t] for t in range(i1 + 1, len(u))]
    unr_faltam = [sat.get(trimestres[t], round(nairu - float(gap[t]), 4)) for t in range(i1 + 1, len(u))]
    return {"trimestres": [trimestres[t] for t in obs], "unr": [round(float(u[t]), 4) for t in obs],
            "ultimo": trimestres[i1], "gap_final": round(float(gap[-1]), 6),
            "faltam": faltam, "unr_faltam": unr_faltam,
            "satelite": sat,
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
        histórico ainda sem dado; nos trimestres do satélite, o valor dele) e ``anual`` (lista de ``{ano, media, t4}``:
        média do ano e do 4º trimestre, %, para os anos com algum trimestre
        projetado e os quatro trimestres disponíveis).
    """
    sat = ins.get("satelite") or {}
    gap = ins["gap_final"]
    if ins["faltam"] and ins["faltam"][-1] in sat:
        gap = ins["nairu"] - sat[ins["faltam"][-1]]
    tri = list(ins["faltam"]); val = list(ins["unr_faltam"])
    for q, h in zip(trimestres_proj, hiato_proj):
        if q in sat:            # trecho do satélite: o hiato do desemprego fica implícito
            gap = ins["nairu"] - sat[q]
            tri.append(q); val.append(sat[q])
            continue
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

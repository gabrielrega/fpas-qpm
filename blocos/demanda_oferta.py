"""Componentes da demanda e da oferta a partir da projeção do QPM.

O QPM projeta o PIB. Este bloco projeta os componentes das contas nacionais
trimestrais (índices encadeados dessazonalizados do IBGE, via BCB SGS) por
equações de crescimento em 4 trimestres, estimadas de 2005 a 2025 (sem
2020–21):

``g_k(t) = α_k + β_k·g_PIB(t) + γ_k·Δ4 z(t) + δ_k·y*(t)``,

com ``g_PIB`` o crescimento do PIB em 4 trimestres, ``Δ4 z`` a variação do
hiato do câmbio real em 4 trimestres (+ = depreciação, p.p.) e ``y*`` o hiato
dos EUA (só nas exportações). A agropecuária não depende do ciclo: cresce a
média histórica, salvo nos trimestres que o satélite de safra cobre (desde a
1.21.0, a última edição dele; ADR 0049). O câmbio real entra na demanda
externa e no investimento.

Os componentes não somam o PIB (índices encadeados, sem estoques e sem
discrepância): o bloco diz para onde cada um vai, coerente com o cenário,
mas não fecha a identidade. Bloco a jusante: não volta para a projeção
([ADR 0032](../../adr/0032-inflacao-por-grupo-e-demanda-e-oferta.md)).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

COMPONENTES = {
    "consumo": ("Consumo das famílias", 22110, ["g", "z"]),
    "governo": ("Consumo do governo", 22111, ["g"]),
    "fbcf": ("Investimento (FBCF)", 22113, ["g", "z"]),
    "exportacoes": ("Exportações", 22114, ["z", "yrw"]),
    "importacoes": ("Importações", 22115, ["g", "z"]),
    "agro": ("Agropecuária", 22105, []),
    "industria": ("Indústria", 22106, ["g"]),
    "servicos": ("Serviços", 22107, ["g"]),
}
"""Componente: rótulo, série do SGS (índice dessazonalizado) e regressores além da constante."""

SATELITE_SAFRA = Path(__file__).resolve().parent.parent / "satelites" / "safra" / "saida" / "independente" / "ultima.json"
"""Última edição do satélite de safra."""

INICIO = "2005Q1"
"""Início da amostra de estimação."""
COVID = ("2020Q1", "2021Q4")
"""Trimestres fora da estimação."""


def baixar():
    """Índices dessazonalizados dos componentes (SGS, com cópia local).

    Returns
    -------
    pandas.DataFrame
        Trimestral (índice ``Period``), um componente por coluna, índice
        encadeado (média de 1995 = 100).
    """
    from fpas import dados as D
    df = pd.DataFrame({k: D.serie_sgs(c, "01/01/2000")[0] for k, (_, c, _) in COMPONENTES.items()})
    df.index = pd.DatetimeIndex(df.index).to_period("Q")
    return df.sort_index()


def ler_safra(caminho=SATELITE_SAFRA):
    """Agropecuária dos trimestres ainda não divulgados, pela última edição do satélite de safra.

    Parameters
    ----------
    caminho : pathlib.Path, default `SATELITE_SAFRA`
        Arquivo da edição.

    Returns
    -------
    dict or None
        ``edicao`` e ``va`` (trimestre → variação sobre o mesmo trimestre do
        ano anterior, %); ``None`` sem edição ou sem trimestre pendente.
    """
    p = Path(caminho)
    if not p.exists():
        return None
    ed = json.loads(p.read_text())
    d = ed.get("dados") or {}
    va = {q: v for q, v, div in zip(d.get("trimestres", []), d.get("va", []), d.get("divulgado", [])) if not div}
    return {"edicao": ed.get("edicao"), "va": va} if va else None


def insumos(niveis: pd.DataFrame, trimestres_hist, hist: dict, safra=None):
    """Estima as equações e guarda os níveis recentes.

    Parameters
    ----------
    niveis : pandas.DataFrame
        Saída de `baixar` (ou séries sintéticas nos testes).
    trimestres_hist : list of str
        Trimestres do histórico do QPM.
    hist : dict of list
        Histórico do QPM na unidade exibida: ``D4L_GDP`` (PIB em 4 trimestres,
        %), ``L_Z_GAP`` (hiato do câmbio real, %) e ``L_GDP_RW_GAP`` (hiato dos
        EUA, %), alinhados a `trimestres_hist`.
    safra : dict, optional
        Saída de `ler_safra`: a agropecuária desses trimestres vem do
        satélite.

    Returns
    -------
    dict
        ``ultimo`` (último trimestre com dado dos componentes), ``safra``
        (a de `safra`, ou ``None``), ``niveis``
        (últimos 8 trimestres de cada índice) e, por componente, ``coef``
        (``{"const", "g", "z", "yrw"}``), ``r2`` (``None`` se a série for
        constante) e ``dp`` (desvio do resíduo, p.p.).
    """
    q = pd.PeriodIndex(trimestres_hist, freq="Q")
    x = pd.DataFrame({"g": hist["D4L_GDP"], "z": pd.Series(hist["L_Z_GAP"], index=q).diff(4).to_numpy(),
                      "yrw": hist["L_GDP_RW_GAP"]}, index=q, dtype=float)
    gr = (niveis / niveis.shift(4) - 1) * 100
    ok = (gr.index >= pd.Period(INICIO, freq="Q")) & ((gr.index < pd.Period(COVID[0], freq="Q")) | (gr.index > pd.Period(COVID[1], freq="Q")))
    out = {"ultimo": str(niveis.dropna().index[-1]), "safra": safra,
           "niveis": {"trimestres": [str(p) for p in niveis.index[-8:]],
                      **{k: [round(float(v), 4) for v in niveis[k].iloc[-8:]] for k in COMPONENTES}}}
    for k, (_, _, regs) in COMPONENTES.items():
        d = pd.concat([gr[k][ok].rename("y"), x[regs]], axis=1, join="inner").dropna()
        X = np.column_stack([np.ones(len(d))] + [d[r] for r in regs])
        b, *_ = np.linalg.lstsq(X, d["y"].to_numpy(), rcond=None)
        res = d["y"].to_numpy() - X @ b
        coef = {"const": round(float(b[0]), 4), "g": 0.0, "z": 0.0, "yrw": 0.0}
        coef.update({r: round(float(v), 4) for r, v in zip(regs, b[1:])})
        vy = float(d["y"].var())
        r2 = round(float(1 - res.var() / vy), 3) if vy > 0 else None   # série constante: R² indefinido
        out[k] = {"coef": coef, "r2": r2, "dp": round(float(res.std()), 3), "n": len(d)}
    return out


def projetar(ins: dict, trimestres_hist, trimestres_proj, hist: dict, proj: dict):
    """Componentes da demanda e da oferta nos trimestres projetados.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_hist, trimestres_proj : list of str
        Trimestres do histórico e da projeção do QPM.
    hist, proj : dict of list
        ``D4L_GDP``, ``L_Z_GAP`` e ``L_GDP_RW_GAP`` na unidade exibida.

    Returns
    -------
    dict
        ``trimestral`` (``trimestres`` e, por componente, crescimento em 4
        trimestres, %; a agropecuária do satélite de safra nos trimestres que
        ele cobre) e ``anual`` (``{ano, componente: crescimento da média
        anual, %}`` para anos completos com algum trimestre projetado).
    """
    tri = list(trimestres_hist) + list(trimestres_proj)
    z = pd.Series(list(hist["L_Z_GAP"]) + list(proj["L_Z_GAP"]), index=tri, dtype=float)
    dz = z.diff(4)
    g = dict(zip(tri, list(hist["D4L_GDP"]) + list(proj["D4L_GDP"])))
    y = dict(zip(tri, list(hist["L_GDP_RW_GAP"]) + list(proj["L_GDP_RW_GAP"])))
    ult = pd.Period(ins["ultimo"], freq="Q")
    nivel = {k: dict(zip(ins["niveis"]["trimestres"], ins["niveis"][k])) for k in COMPONENTES}
    trim = {k: [] for k in COMPONENTES}
    qs = []
    for q in trimestres_proj:
        p = pd.Period(q, freq="Q")
        if p <= ult:
            continue
        qs.append(q)
        sf = (ins.get("safra") or {}).get("va", {})
        for k in COMPONENTES:
            c = ins[k]["coef"]
            gk = c["const"] + c["g"] * float(g[q]) + c["z"] * float(dz[q]) + c["yrw"] * float(y[q])
            if k == "agro" and q in sf:
                gk = float(sf[q])
            trim[k].append(round(gk, 3))
            nivel[k][q] = nivel[k][str(p - 4)] * (1 + gk / 100)
    anual = []
    for a in sorted({int(q[:4]) for q in qs}):
        cur, ant = [f"{a}Q{i}" for i in range(1, 5)], [f"{a - 1}Q{i}" for i in range(1, 5)]
        if all(q in nivel["consumo"] for q in cur + ant):
            anual.append({"ano": a, **{k: round(float((np.mean([nivel[k][q] for q in cur]) / np.mean([nivel[k][q] for q in ant]) - 1) * 100), 2)
                                       for k in COMPONENTES}})
    return {"trimestral": {"trimestres": qs, **trim}, "anual": anual}

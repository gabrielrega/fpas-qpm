"""Avaliação ex post das projeções da casa.

Para cada rodada congelada, nos trimestres que já têm dado, decompõe o erro
(realizado − casa) em três partes que somam o erro:

- julgamento  = base do modelo − casa: o que os tunes acrescentaram (com sinal
  trocado: positivo se os tunes puxaram a projeção para baixo do realizado);
- dados       = base com dados revistos − base: o que a revisão do histórico
  até o último trimestre da rodada mudou na projeção do mesmo modelo;
- modelo e choques = realizado − base com dados revistos: o que o modelo,
  com o histórico correto, não previu.

"Base com dados revistos" refaz o filtro e a projeção com a solução e os
choques da vintage da rodada, sobre a base da vintage mais recente cortada no
último trimestre da rodada, mais a borda irregular gravada na vintage da
rodada (os dados parciais como eram então; ADR 0043). O resultado não fica no repositório: é recalculado
a cada publicação (qpm/publicar.py).

Uso: ``python -m qpm.avaliar``  (imprime um resumo)
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from . import chave_vintage
from . import modelo as M
from . import motor, rodada

RAIZ = Path(__file__).resolve().parent.parent
VARIAVEIS = {
    "D4L_CPI": "IPCA 12 meses (%)",
    "DLA_CPI": "IPCA tri anualizado, dessaz. (%)",
    "DLA_GDP": "PIB tri anualizado, dessaz. (%)",
    "RS": "Selic (% a.a., média do tri)",
    "S": "Câmbio R$/US$ (média do tri)",
}


def _exibir(estado, v, x):
    x = np.asarray(x, float)
    if v in ("S", "L_S"):
        return np.exp(x / 100)
    if v in estado["taxas_log"]:
        return np.expm1(x / 100) * 100
    return x


def base_revista(estado_r, base_agora: pd.DataFrame):
    """Projeção do modelo da rodada com o histórico revisto.

    Refaz o filtro e a projeção com a solução e os desvios dos choques da
    vintage da rodada, sobre a base mais recente cortada no último trimestre da
    rodada. Isola o efeito da revisão de dados.

    Parameters
    ----------
    estado_r : dict
        ``estado.json`` da vintage de base da rodada.
    base_agora : pandas.DataFrame
        Base trimestral da vintage mais recente, nas unidades do modelo.

    Returns
    -------
    dict of numpy.ndarray
        Projeção trimestral, na unidade exibida, das variáveis de `VARIAVEIS`.
    """
    s = estado_r["solucao"]
    var = estado_r["variaveis"]
    m = SimpleNamespace(variaveis=var, choques=estado_r["choques"], idx=var.index)
    sol = SimpleNamespace(modelo=m, c=np.array(s["c"]), P=np.array(s["P"]), Q=np.array(s["Q"]))
    obs = estado_r.get("observaveis") or [o for o in M.OBSERVAVEIS if o in var]
    T = pd.Period(estado_r["ultimo_trimestre"], freq="Q")
    b = base_agora.loc[:T]
    # Borda irregular da rodada: os mesmos dados parciais de então (ADR 0043)
    bo = None
    if estado_r.get("borda"):
        eb = estado_r["borda"]
        bo = pd.DataFrame({v: np.array([np.nan if x is None else x for x in vals], float)
                           for v, vals in eb["observado"].items()},
                          index=pd.PeriodIndex(eb["trimestres"], freq="Q"))
    f = rodada.filtrar(sol, b, bo, desvios=estado_r["desvios_choques"], observaveis=obs)
    X, _ = motor.projetar(sol, f["xs"][-1], len(estado_r["trimestres_proj"]),
                          borda=f["borda"] if len(f["borda"]) else None)
    out = {v: _exibir(estado_r, v, X[:, var.index(v)]) for v in VARIAVEIS if v != "S"}
    out["S"] = _exibir(estado_r, "S", X[:, var.index("L_S")])
    return out


def avaliar(rodada: dict, estado_r: dict, estado_agora: dict, base_agora: pd.DataFrame) -> dict:
    """Avaliação ex post de uma rodada congelada.

    Para cada trimestre projetado que já tem dado, o erro (realizado − casa) se
    decompõe em julgamento (base − casa), revisão de dados (base revista −
    base) e modelo e choques (realizado − base revista). As três parcelas somam
    o erro.

    Parameters
    ----------
    rodada : dict
        Resultado congelado (``.resultado.json``), com a chave ``arquivo``.
    estado_r : dict
        Estado da vintage de base da rodada.
    estado_agora : dict
        Estado da vintage mais recente.
    base_agora : pandas.DataFrame
        Base trimestral da vintage mais recente.

    Returns
    -------
    dict
        ``status`` (``"aguardando"`` ou ``"avaliada"``) e, por variável, linhas
        trimestrais com realizado, casa, base, base revista e as três parcelas,
        na unidade exibida (%, % a.a., R$/US$). Se a rodada guardou o leque
        (desde a 1.3.0), cada linha diz também se o realizado caiu dentro das
        faixas de 70% e 90% (``dentro_70``, ``dentro_90``), e ``cobertura``
        resume a fração dentro de cada faixa, para conferir a calibração.
    """
    proj = estado_r["trimestres_proj"]
    hist_agora = estado_agora["trimestres_hist"]
    comuns = [q for q in proj if q in hist_agora]
    out = {"arquivo": rodada["arquivo"], "rodada": rodada.get("rodada"), "autor": rodada.get("autor"),
           "base_vintage": rodada["base_vintage"], "vintage_avaliacao": estado_agora["vintage"],
           "trimestres": comuns, "variaveis": {}}
    if not comuns:
        out["status"] = "aguardando"
        out["proximo"] = proj[0]
        return out
    out["status"] = "avaliada"
    rev = base_revista(estado_r, base_agora)
    bandas = (rodada.get("leque") or {}).get("bandas", {})
    cob = {"70": [], "90": []}
    for v, rot in VARIAVEIS.items():
        linhas = []
        for q in comuns:
            i, j = proj.index(q), hist_agora.index(q)
            real = estado_agora["hist"][v][j]
            casa = rodada["projecao"][v][i]
            base = estado_r["base"][v][i]
            br = float(rev[v][i])
            if None in (real, casa, base):
                continue
            lin = {"trimestre": q, "realizado": real, "casa": casa, "base": base, "base_revista": round(br, 4),
                   "erro": round(real - casa, 4),
                   "julgamento": round(base - casa, 4),
                   "dados": round(br - base, 4),
                   "modelo_choques": round(real - br, 4)}
            if v in bandas:
                for n in ("70", "90"):
                    dentro = bandas[v][n]["inferior"][i] <= real <= bandas[v][n]["superior"][i]
                    lin[f"dentro_{n}"] = dentro
                    cob[n].append(dentro)
            linhas.append(lin)
        out["variaveis"][v] = {"rotulo": rot, "linhas": linhas}
    if cob["70"]:
        out["cobertura"] = {n: {"dentro": int(sum(x)), "total": len(x), "fracao": round(sum(x) / len(x), 3)} for n, x in cob.items()}
    return out


# Fonte do tune -> satélite, para rodadas anteriores ao registro de origem
_PREFIXOS = {"satélite IPCA": "ipca", "IPCA divulgado": "ipca", "satélite PIB": "pib", "premissas EUA": "externo"}


def origem_do_tune(t):
    """Satélite e edição de onde veio um tune.

    Usa o campo ``origem`` gravado pelo painel (desde a 1.2.0); nas rodadas
    anteriores, reconhece o satélite pelo início do motivo.

    Parameters
    ----------
    t : dict
        Tune da rodada (``var``, ``trimestre``, ``valor``, ``motivo`` e,
        opcionalmente, ``origem``).

    Returns
    -------
    dict or None
        ``{"satelite", "edicao", "modo"}``, ou ``None`` se o tune é julgamento
        do analista.
    """
    o = t.get("origem")
    if isinstance(o, dict) and o.get("satelite"):
        return {"satelite": o["satelite"], "edicao": o.get("edicao"), "modo": o.get("modo", "independente")}
    m = t.get("motivo") or ""
    for p, chave in _PREFIXOS.items():
        if m.startswith(p):
            return {"satelite": chave, "edicao": None, "modo": "independente"}
    return None


def uso_satelites(rodada: dict, estado_r: dict, estado_agora: dict) -> list:
    """Desempenho das sugestões de satélite aplicadas numa rodada.

    Para cada tune que veio de um satélite e cujo trimestre já tem dado,
    compara o valor sugerido com o realizado e com a base do modelo da rodada.

    Parameters
    ----------
    rodada : dict
        Resultado congelado.
    estado_r : dict
        Estado da vintage de base da rodada.
    estado_agora : dict
        Estado da vintage mais recente.

    Returns
    -------
    list of dict
        Uma linha por tune avaliável: satélite, edição, variável, trimestre,
        sugerido, base, realizado e os erros (realizado − sugerido e
        realizado − base), na unidade exibida.
    """
    proj, hist = estado_r["trimestres_proj"], estado_agora["trimestres_hist"]
    linhas = []
    for t in rodada.get("tunes", []):
        o = origem_do_tune(t)
        v, q = t.get("var"), t.get("trimestre")
        if not o or q not in hist or q not in proj or v not in estado_agora["hist"] or v not in estado_r["base"]:
            continue
        real = estado_agora["hist"][v][hist.index(q)]
        base = estado_r["base"][v][proj.index(q)]
        if real is None or base is None:
            continue
        sug = float(t["valor"])
        linhas.append({"rodada": rodada.get("rodada"), "arquivo": rodada.get("arquivo"), **o, "var": v, "trimestre": q,
                       "sugerido": sug, "base": base, "realizado": real,
                       "erro_satelite": round(real - sug, 4), "erro_base": round(real - base, 4)})
    return linhas


def resumo_satelites(linhas: list) -> dict:
    """Agrega o uso dos satélites em todas as rodadas.

    Parameters
    ----------
    linhas : list of dict
        Saídas de `uso_satelites` de todas as rodadas.

    Returns
    -------
    dict
        Por satélite: ``n``, ``rmse_satelite``, ``rmse_base`` (mesmos
        trimestres e variáveis), ``ganho`` (``rmse_base − rmse_satelite``;
        positivo quando usar o satélite melhorou a projeção) e as linhas.
    """
    out = {}
    for l in linhas:
        out.setdefault(l["satelite"], []).append(l)
    res = {}
    for sat, ls in out.items():
        es = np.array([l["erro_satelite"] for l in ls]); eb = np.array([l["erro_base"] for l in ls])
        rs, rb = float(np.sqrt(np.mean(es ** 2))), float(np.sqrt(np.mean(eb ** 2)))
        res[sat] = {"n": len(ls), "rmse_satelite": round(rs, 4), "rmse_base": round(rb, 4),
                    "ganho": round(rb - rs, 4), "linhas": ls}
    return res


def avaliar_todas(raiz: Path = RAIZ):
    """Avalia todas as rodadas congeladas contra a vintage mais recente.

    Parameters
    ----------
    raiz : pathlib.Path, optional
        Raiz do repositório.

    Returns
    -------
    list of dict
        Uma avaliação por rodada (ver `avaliar`).
    """
    vint = sorted((p.name for p in (raiz / "vintages").iterdir() if (p / "estado.json").exists()), key=chave_vintage)
    if not vint:
        return []
    agora = json.loads((raiz / "vintages" / vint[-1] / "estado.json").read_text())
    base = pd.read_csv(raiz / "vintages" / vint[-1] / "base.csv")
    base["trimestre"] = pd.PeriodIndex(base["trimestre"], freq="Q")
    base = base.set_index("trimestre")
    res = []
    for f in sorted((raiz / "rodadas").glob("*.resultado.json")):
        r = json.loads(f.read_text())
        r["arquivo"] = f.name
        ev = raiz / "vintages" / r["base_vintage"] / "estado.json"
        if not ev.exists():
            continue
        est_r = json.loads(ev.read_text())
        a = avaliar(r, est_r, agora, base)
        a["satelites"] = uso_satelites(r, est_r, agora)
        res.append(a)
    return res


def main():
    """Imprime o resumo da avaliação ex post de todas as rodadas."""
    for a in avaliar_todas():
        if a["status"] == "aguardando":
            print(f"{a['arquivo']}: aguardando dados (primeiro trimestre avaliável: {a['proximo']})")
            continue
        print(f"{a['arquivo']} (avaliada com {a['vintage_avaliacao']}):")
        for v, d in a["variaveis"].items():
            for l in d["linhas"]:
                print(f"  {v:8s} {l['trimestre']}: erro {l['erro']:+.2f} = julgamento {l['julgamento']:+.2f}"
                      f" + dados {l['dados']:+.2f} + modelo/choques {l['modelo_choques']:+.2f}")


if __name__ == "__main__":
    main()

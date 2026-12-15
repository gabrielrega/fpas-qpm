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
último trimestre da rodada. O resultado não fica no repositório: é recalculado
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
from . import motor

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
    xs = motor.kalman(sol, b.reindex(columns=obs).to_numpy(float), obs, desvios=estado_r["desvios_choques"])
    if "PTAX" in b and np.isfinite(b["PTAX"].iloc[-1]):
        xs[-1, var.index("L_S")] = 100 * np.log(b["PTAX"].iloc[-1])
    X, _ = motor.projetar(sol, xs[-1], len(estado_r["trimestres_proj"]))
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
        na unidade exibida (%, % a.a., R$/US$).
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
            linhas.append({"trimestre": q, "realizado": real, "casa": casa, "base": base, "base_revista": round(br, 4),
                           "erro": round(real - casa, 4),
                           "julgamento": round(base - casa, 4),
                           "dados": round(br - base, 4),
                           "modelo_choques": round(real - br, 4)})
        out["variaveis"][v] = {"rotulo": rot, "linhas": linhas}
    return out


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
        res.append(avaliar(r, json.loads(ev.read_text()), agora, base))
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

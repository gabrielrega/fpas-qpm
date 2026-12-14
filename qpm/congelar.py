"""Congela a projeção da casa a partir de um arquivo de tunes.

Uso: python -m qpm.congelar rodadas/2026-12-15-gabriel.json

O arquivo de tunes (gerado pela interface) tem o formato:
{
  "rodada": "2026-12",
  "base_vintage": "2026-12-13",
  "autor": "Gabriel",
  "nota": "texto livre",
  "tunes": [{"var": "RS", "trimestre": "2026Q4", "valor": 15.0, "motivo": "Copom"}]
}
A projeção é refeita com a solução e o estado gravados na vintage de base, para
que o resultado não mude quando os dados forem atualizados depois.
O resultado vai para rodadas/<nome>.resultado.json.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from . import modelo as M
from . import motor, rodada

RAIZ = Path(__file__).resolve().parent.parent


def solucao_da_vintage(estado):
    s = estado["solucao"]
    m = SimpleNamespace(variaveis=estado["variaveis"], choques=estado["choques"],
                        idx=lambda v: estado["variaveis"].index(v))
    sol = SimpleNamespace(modelo=m, c=np.array(s["c"]), P=np.array(s["P"]), Q=np.array(s["Q"]))
    return m, sol, np.array(s["x0"])


def validar(estado, rod):
    erros = []
    proj = estado["trimestres_proj"]
    vistos = {}
    for i, t in enumerate(rod.get("tunes", [])):
        if t.get("var") not in M.TUNAVEIS:
            erros.append(f"tune {i + 1}: variável {t.get('var')!r} não é tunável")
            continue
        if t.get("trimestre") not in proj:
            erros.append(f"tune {i + 1}: trimestre {t.get('trimestre')!r} fora do horizonte {proj[0]}–{proj[-1]}")
            continue
        try:
            v = float(t["valor"])
            if not np.isfinite(v) or (t["var"] == "S" and v <= 0):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            erros.append(f"tune {i + 1}: valor inválido")
            continue
        ch = (t["trimestre"], M.TUNAVEIS[t["var"]]["choque"])
        if ch in vistos:
            erros.append(f"tune {i + 1}: {t['var']} e {vistos[ch]} em {t['trimestre']} usam o mesmo choque")
        vistos[ch] = t["var"]
    return erros


def calcular(estado, tunes, usar_curto_prazo=True):
    """Projeção com tunes, nas unidades exibidas. Mesma conta de site/motor.js.
    Os tunes do analista se somam aos do curto prazo automático da vintage."""
    m, sol, x0 = solucao_da_vintage(estado)
    proj = estado["trimestres_proj"]
    tunes = motor.combinar(estado.get("curto_prazo", []), tunes, usar_curto_prazo)
    tt = [{"var": t["var"], "passo": proj.index(t["trimestre"]) + 1, "valor": t["valor"]} for t in tunes]
    X, E = motor.projetar(sol, x0, len(proj), tt)
    series = rodada.series_exibidas(m, X)
    h = estado["hist"]
    anual = rodada.tabela_anual(estado["trimestres_hist"] + proj,
                                {k: h[k] + series[k] for k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]})
    choques = {estado["choques"][j]: rodada._r(E[:, j]) for j in range(E.shape[1]) if np.any(E[:, j] != 0)}
    return series, anual, choques, tunes


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    arq = Path(argv[0])
    rod = json.loads(arq.read_text())
    vint = RAIZ / "vintages" / rod["base_vintage"] / "estado.json"
    if not vint.exists():
        print(f"vintage {rod['base_vintage']} não encontrada", file=sys.stderr)
        return 1
    estado = json.loads(vint.read_text())
    erros = validar(estado, rod)
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    usar_cp = bool(rod.get("usar_curto_prazo", True))
    series, anual, choques, usados = calcular(estado, rod.get("tunes", []), usar_cp)
    res = {
        "arquivo": arq.name,
        "rodada": rod.get("rodada"),
        "autor": rod.get("autor"),
        "nota": rod.get("nota", ""),
        "base_vintage": rod["base_vintage"],
        "ultimo_trimestre": estado["ultimo_trimestre"],
        "congelado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "tunes": rod.get("tunes", []),
        "usar_curto_prazo": usar_cp,
        "tunes_aplicados": usados,
        "trimestres_proj": estado["trimestres_proj"],
        "projecao": series,
        "anual": anual,
        "choques_usados": choques,
    }
    saida = arq.with_name(arq.stem + ".resultado.json")
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(f"projeção da casa congelada em {saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

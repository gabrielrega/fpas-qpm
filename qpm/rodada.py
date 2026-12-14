"""Rodada automática: baixa os dados, filtra, projeta o cenário base do modelo
e grava a vintage e os dados do painel.

Uso: python -m qpm.rodada [--forcar]
Só grava uma vintage nova quando a base de dados mudou (ou com --forcar).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import dados, motor
from . import modelo as M

RAIZ = Path(__file__).resolve().parent.parent
VINTAGES = RAIZ / "vintages"
SITE_DADOS = RAIZ / "site" / "data"
HORIZONTE = 16

MOSTRAR = list(M.ROTULOS)


def _r(a, n=4):
    return [None if (x is None or not np.isfinite(x)) else round(float(x), n) for x in a]


def estimar(base: pd.DataFrame):
    m = motor.ler_modelo()
    sol = motor.resolver(m)
    Y = base[M.OBSERVAVEIS].to_numpy(float)
    xs = motor.kalman(sol, Y, M.OBSERVAVEIS)
    # Câmbio nominal: identidade fora do filtro; nível vem direto da PTAX
    if "PTAX" in base and np.isfinite(base["PTAX"].iloc[-1]):
        xs[-1, m.idx("L_S")] = 100 * np.log(base["PTAX"].iloc[-1])
    return m, sol, xs


def tabela_anual(trimestres, series):
    """Tabela anual a partir de séries trimestrais na unidade exibida.

    series: dict com DLA_GDP, D4L_CPI, RS, S, L_GDP_GAP (listas alinhadas a
    `trimestres`, histórico e projeção juntos)."""
    df = pd.DataFrame(series, index=pd.PeriodIndex(trimestres, freq="Q"))
    # Nível do PIB a partir das taxas trimestrais anualizadas
    nivel = (1 + df["DLA_GDP"] / 100) ** 0.25
    nivel = nivel.fillna(1).cumprod()
    ano = df.index.year
    linhas = []
    for a in sorted(set(ano)):
        q = df[ano == a]
        if len(q) < 4:
            continue
        ant = nivel[ano == a - 1]
        pib = (nivel[ano == a].mean() / ant.mean() - 1) * 100 if len(ant) == 4 else None
        linhas.append({
            "ano": int(a),
            "pib": None if pib is None else round(pib, 2),
            "ipca": round(float(q["D4L_CPI"].iloc[-1]), 2),
            "selic_4t": round(float(q["RS"].iloc[-1]), 2),
            "cambio_4t": round(float(q["S"].iloc[-1]), 3),
            "hiato_medio": round(float(q["L_GDP_GAP"].mean()), 2),
        })
    return linhas


def series_exibidas(m, X, extra_s=None):
    out = {}
    for v in MOSTRAR:
        out[v] = _r(motor.exibir(v, X[:, m.idx(v)]))
    out["S"] = _r(motor.exibir("S", X[:, m.idx("L_S")]))
    if extra_s is not None:
        out["S"] = _r(extra_s)
    return out


def montar_estado(base, m, sol, xs, vintage, meta, parcial, curto_prazo=None):
    T = base.index[-1]
    trim_hist = [str(q) for q in base.index]
    trim_proj = [str(T + i) for i in range(1, HORIZONTE + 1)]
    # Cenário base: modelo condicionado ao bloco de curto prazo automático
    curto_prazo = curto_prazo or []
    tt = [{"var": t["var"], "passo": trim_proj.index(t["trimestre"]) + 1, "valor": t["valor"]}
          for t in curto_prazo if t["trimestre"] in trim_proj]
    Xb, _ = motor.projetar(sol, xs[-1], HORIZONTE, tt)
    Xp, _ = motor.projetar(sol, xs[-1], HORIZONTE)  # modelo puro, só para referência

    hist = series_exibidas(m, xs, extra_s=base["PTAX"].to_numpy())
    proj = series_exibidas(m, Xb)
    obs = {v: _r(motor.exibir(v, base[v].to_numpy())) for v in M.OBSERVAVEIS if v != "L_GDP" and v != "L_Z"}

    anual = tabela_anual(trim_hist + trim_proj,
                         {k: hist[k] + proj[k] for k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]})

    return {
        "vintage": vintage,
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "repo": os.environ.get("GITHUB_REPOSITORY", ""),
        "ultimo_trimestre": str(T),
        "trimestres_hist": trim_hist,
        "trimestres_proj": trim_proj,
        "variaveis": m.variaveis,
        "choques": m.choques,
        "taxas_log": M.TAXAS_LOG,
        "tunaveis": M.TUNAVEIS,
        "rotulos": dict(M.ROTULOS, S="Câmbio R$/US$ (média do tri)"),
        "solucao": {"c": _r(sol.c, 10), "P": [_r(l, 10) for l in sol.P],
                    "Q": [_r(l, 10) for l in sol.Q], "x0": _r(xs[-1], 8)},
        "hist": hist,
        "observado": obs,
        "base": proj,
        "anual_base": anual,
        "parcial": parcial,
        "curto_prazo": curto_prazo,
        "anual_modelo_puro": tabela_anual(trim_hist + trim_proj,
                                          {k: hist[k] + v for k, v in series_exibidas(m, Xp).items()
                                           if k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]}),
        "fontes": meta["fontes"],
        "parametros": M.PARAMETROS,
        "desvios_choques": M.CHOQUES,
    }


def mudancas(novo, velho):
    """O que mudou no cenário base desde a vintage anterior."""
    if not velho:
        return None
    out = {"vintage_anterior": velho["vintage"], "anual": [], "ultimo_trimestre": {}}
    va = {l["ano"]: l for l in velho.get("anual_base", [])}
    for l in novo["anual_base"]:
        if l["ano"] in va:
            d = {"ano": l["ano"]}
            for k in ["pib", "ipca", "selic_4t", "cambio_4t", "hiato_medio"]:
                a, b = l.get(k), va[l["ano"]].get(k)
                d[k] = None if a is None or b is None else round(a - b, 3)
            out["anual"].append(d)
    # Revisão do hiato e do juro neutro estimados para o último trimestre comum
    th = velho["trimestres_hist"]
    comum = velho["ultimo_trimestre"]
    if comum in novo["trimestres_hist"]:
        i_n = novo["trimestres_hist"].index(comum); i_v = th.index(comum)
        for v in ["L_GDP_GAP", "RR_BAR", "L_Z_GAP", "DLA_GDP_BAR"]:
            a, b = novo["hist"][v][i_n], velho["hist"][v][i_v]
            out["ultimo_trimestre"][v] = {"trimestre": comum, "novo": a, "anterior": b,
                                          "revisao": None if a is None or b is None else round(a - b, 3)}
    novos = novo["trimestres_hist"][novo["trimestres_hist"].index(comum) + 1:] if comum in novo["trimestres_hist"] else []
    out["trimestres_novos"] = novos
    return out


def _ultima_vintage():
    if not VINTAGES.exists():
        return None
    vs = sorted(p for p in VINTAGES.iterdir() if (p / "estado.json").exists())
    return vs[-1] if vs else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--forcar", action="store_true")
    args = ap.parse_args(argv)

    bruto, meta = dados.baixar()
    base = dados.montar(bruto)
    csv = base.round(6).to_csv()
    # A vintage muda quando mudam os dados ou o próprio modelo
    modelo_txt = (RAIZ / "qpm" / "modelo.py").read_text() + (RAIZ / "qpm" / "motor.py").read_text()
    cp = dados.curto_prazo(bruto, base.index[-1])
    cp_txt = json.dumps([[t["var"], t["trimestre"], round(t["valor"], 2)] for t in cp])
    h = hashlib.sha256((csv + modelo_txt + cp_txt).encode()).hexdigest()[:16]

    ult = _ultima_vintage()
    if ult and not args.forcar and (ult / "hash.txt").read_text().strip() == h:
        print(f"dados sem mudança desde {ult.name}; nada a fazer")
        return 0

    # Nome da vintage: data de hoje; se já houver uma, recebe sufixo (-2, -3...)
    # para nunca sobrescrever um registro gravado
    vintage = dt.date.today().isoformat()
    n = 2
    while (VINTAGES / vintage).exists():
        vintage = f"{dt.date.today().isoformat()}-{n}"
        n += 1
    m, sol, xs = estimar(base)
    estado = montar_estado(base, m, sol, xs, vintage, meta, dados.parcial(bruto, base.index[-1]), cp)
    velho = json.loads((ult / "estado.json").read_text()) if ult else None
    estado["mudancas"] = mudancas(estado, velho)

    pasta = VINTAGES / vintage
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "base.csv").write_text(csv)
    (pasta / "hash.txt").write_text(h + "\n")
    (pasta / "estado.json").write_text(json.dumps(estado, ensure_ascii=False))
    print(f"vintage {vintage} gravada (último trimestre {estado['ultimo_trimestre']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

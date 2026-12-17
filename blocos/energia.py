"""Energia a jusante: demanda de combustíveis e de eletricidade e preços de energia.

* **Demanda:** crescimento anual das vendas de diesel e do ciclo Otto
  (gasolina C mais 0,7 do etanol hidratado; ANP) e da carga de energia do SIN
  (ONS), por regressões no crescimento do PIB, estimadas de 2004 em diante
  sem 2020–21. Projeção com o PIB da tabela anual da projeção, a partir do
  último ano completo.
* **Preços:** gasolina, diesel e gás de botijão no IPCA (dezembro sobre
  dezembro) da última edição do satélite de combustíveis, nos anos que ela
  cobre.

As séries de vendas e de carga vêm da cópia local do satélite de atividade
(``dados/cache``); sem elas, o bloco fica de fora. Não volta para a projeção
(ADR 0058).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SATELITE_COMBUSTIVEIS = Path(__file__).resolve().parent.parent / "satelites" / "combustiveis" / "saida" / "ultima.json"
"""Última edição do satélite de combustíveis."""

SERIES = {"diesel": ("anp_diesel", "Vendas de diesel (mil m³)"), "otto": ("anp_otto", "Ciclo Otto (mil m³ de gasolina equivalente)"),
          "carga": ("ons_carga", "Carga de energia do SIN (MWmed)")}
"""Demanda: chave → (cópia local, rótulo)."""


def _anual(s, como):
    s = s.dropna()
    s.index = pd.DatetimeIndex(s.index)
    g = s.groupby(s.index.year)
    n = g.count()
    v = g.sum() if como == "soma" else g.mean()
    completo = n >= (12 if como == "soma" else 360)
    return v[completo]


def insumos(base, cache=None, satelite=SATELITE_COMBUSTIVEIS):
    """Elasticidades ao PIB e últimos níveis anuais.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral da rodada (usa ``L_GDP``, 100·log do PIB).
    cache : pathlib.Path, optional
        Pasta da cópia local (padrão: ``fpas.dados.CACHE``).
    satelite : pathlib.Path
        Edição do satélite de combustíveis.

    Returns
    -------
    dict or None
        Por série de `SERIES`: ``coef`` (``a`` e ``b``), ``ultimo_ano`` e
        ``nivel``; ``precos`` (item → ano → % dez/dez) e ``precos_edicao``;
        ``None`` sem nenhuma série.
    """
    from fpas import dados as fdados

    cache = Path(cache) if cache else fdados.CACHE
    pib = np.exp(base["L_GDP"].dropna() / 100)
    pib.index = pd.PeriodIndex(pib.index.astype(str), freq="Q")
    pa = pib.groupby(pib.index.year).sum()
    pa = pa[pib.groupby(pib.index.year).count() == 4]
    gpib = 100 * (pa / pa.shift(1) - 1)
    out = {}
    for k, (arq, _) in SERIES.items():
        f = cache / f"{arq}.csv"
        if not f.exists():
            continue
        s = pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0]
        a = _anual(s, "media" if k == "carga" else "soma")
        g = 100 * (a / a.shift(1) - 1)
        d = pd.DataFrame({"g": g, "pib": gpib}).dropna()
        d = d[(d.index >= 2004) & ~d.index.isin([2020, 2021])]
        if len(d) < 8:
            continue
        b, c = np.polyfit(d["pib"], d["g"], 1)
        out[k] = {"coef": {"a": float(c), "b": float(b)}, "ultimo_ano": int(a.index.max()),
                  "nivel": float(a.iloc[-1] / (1e3 if k != "carga" else 1)), "dp": float(np.std(d["g"] - (c + b * d["pib"])))}
    if not out:
        return None
    p = Path(satelite)
    if p.exists():
        ed = json.loads(p.read_text())
        out["precos"] = (ed.get("dados") or {}).get("anual")
        out["precos_edicao"] = ed.get("edicao")
    return out


def projetar(ins, anual):
    """Demanda e preços de energia por ano.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    anual : list of dict
        Tabela anual da projeção (``ano``, ``pib`` em %).

    Returns
    -------
    dict
        ``anual``: por ano, crescimento (%) e nível de cada série de
        `SERIES` e os preços de energia do satélite; ``coef``.
    """
    pib = {int(l["ano"]): l.get("pib") for l in anual}
    anos = sorted(a for a in pib if any(a > ins[k]["ultimo_ano"] for k in SERIES if k in ins))
    linhas = []
    nivel = {k: ins[k]["nivel"] for k in SERIES if k in ins}
    for a in anos:
        lin = {"ano": a}
        for k in SERIES:
            if k not in ins or a <= ins[k]["ultimo_ano"] or pib.get(a) is None:
                continue
            g = ins[k]["coef"]["a"] + ins[k]["coef"]["b"] * float(pib[a])
            nivel[k] *= 1 + g / 100
            lin[k] = round(g, 3)
            lin[f"{k}_nivel"] = round(nivel[k], 1)
        for item, por_ano in (ins.get("precos") or {}).items():
            if por_ano.get(str(a)) is not None:
                lin[f"{item}_ipca"] = round(float(por_ano[str(a)]), 3)
        if len(lin) > 1:
            linhas.append(lin)
    return {"anual": linhas, "coef": {k: ins[k]["coef"] for k in SERIES if k in ins}}

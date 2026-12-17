"""Satélite de atividade de alta frequência do FPAS, no contrato comum dos
satélites (`fpas.satelite`).

Uso: ``python -m satelites.atividade.rodar [--saida DIR] [--forcar]``

Nowcast mensal do IBC-Br pelos indicadores que saem antes dele, índice de
difusão e carga semanal de energia. Não sugere tunes (ADR 0050).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import atividade_modelo as am

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1, sinal=False):
    t = f"{v:+.{d}f}" if sinal else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−")


def calcular(D):
    """Variações, nowcast até o fim do trimestre, avaliação, difusão e carga semanal.

    Parameters
    ----------
    D : dict
        Saída de `atividade_modelo.coleta`.

    Returns
    -------
    dict
        ``X``, ``nowcast``, ``trimestre`` (IBC-Br do trimestre do último mês
        previsto, % sobre o mesmo trimestre do ano anterior, ou ``None``),
        ``aval``, ``difusao`` e ``semanal``.
    """
    X = am.variacoes(D["mensal"])
    com = [X[r].dropna().index[-1] for _, regs in am.NIVEIS for r in regs]
    ult = max(com + [X["ibc"].dropna().index[-1] + pd.DateOffset(months=1)])
    fim_tri = pd.Period(ult, freq="Q").end_time.normalize().replace(day=1)
    nc = am.nowcast(X, fim_tri)
    ibc = D["mensal"]["ibc"]
    q = pd.Period(fim_tri, freq="Q")
    meses = pd.date_range(q.start_time, periods=3, freq="MS")
    v = {pd.Timestamp(n["mes"] + "-01"): n["ibc"] for n in nc}
    tri = None
    if all(np.isfinite(X["ibc"].get(m, np.nan)) or m in v for m in meses):
        base = np.array([ibc.get(m - pd.DateOffset(months=12), np.nan) for m in meses])
        g = np.array([v.get(m, X["ibc"].get(m)) for m in meses], float)
        if np.all(np.isfinite(base)):
            tri = {"trimestre": str(q), "ibc": float(100 * ((base * (1 + g / 100)).sum() / base.sum() - 1))}
    return {"X": X, "nowcast": nc, "trimestre": tri, "aval": am.avaliar(X), "difusao": am.difusao(X),
            "semanal": am.carga_semanal(D["carga_diaria"])}


def editar(R, D, ficha):
    """Monta a edição.

    Parameters
    ----------
    R : dict
        Saída de `calcular`.
    D : dict
        Coleta.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    X, nc, av = R["X"], R["nowcast"], R["aval"]
    ult_ibc = X["ibc"].dropna().index[-1]
    lin_n = [[n["mes"], n["modelo"], n["ibc"], n["ibc"] - 1.645 * n["dp"], n["ibc"] + 1.645 * n["dp"]] for n in nc]
    tab_n = fs.tabela("Nowcast do IBC-Br", ["Mês", "Modelo", "IBC-Br (%)", "Faixa de 90%: de", "até"], lin_n,
                      f"Variação sobre o mesmo mês do ano anterior, sem ajuste sazonal. Último IBC-Br divulgado: {ult_ibc:%m/%Y} "
                      f"({_br(float(X['ibc'][ult_ibc]), 1, True)}%). Faixa pelo desvio do resíduo da ponte.", 2, "nowcast")
    ult12 = X.index[-13:]
    ind = ["ibc", "diesel", "otto", "veiculos", "emplacamentos", "carga", "du"]
    nomes = {"ibc": "IBC-Br sem ajuste", "du": "Dias úteis", **am.ROTULOS}
    lin_i = [[nomes[k]] + [None if not np.isfinite(X[k].get(m, np.nan)) else float(X[k][m]) for m in ult12[-6:]] for k in ind]
    tab_i = fs.tabela("Indicadores", ["Indicador"] + [f"{m:%m/%Y}" for m in ult12[-6:]], lin_i,
                      "Variação sobre o mesmo mês do ano anterior, %.", 1, "indicadores")
    dif = R["difusao"].dropna()
    lin_d = [[f"{m:%m/%Y}", float(dif[m])] for m in dif.index[-12:]]
    tab_d = fs.tabela("Índice de difusão", ["Mês", "Indicadores em alta (%)"], lin_d,
                      "Parcela dos indicadores (diesel, ciclo Otto, veículos, emplacamentos e carga) com a média de 3 meses "
                      "da variação em 12 meses positiva.", 0, "difusao")
    tab_a = [[f"{h} {'mês' if h == 1 else 'meses'}", m, e, r, p, n] for h, m, e, r, p, n in av]
    ok = all(e < r for h, m, e, r, p, n in av if m == am.NIVEIS[0][0])
    avaliacao = fav.resumo(ficha["criterio"], "passa" if ok else "nao_passa", tab_a,
                           ["Horizonte", "Modelo", "RMSE", "RMSE passeio", "p (DM)", "Meses"], "p.p.",
                           f"Meses de {am.INICIO_OOS[:4]} em diante, sem 2020–21, ponte estimada até o último IBC-Br de cada origem. "
                           "Os indicadores usam as séries de hoje (pouco revistas).")
    s = R["semanal"]
    g1 = fs.grafico("Carga de energia semanal", [f"{d:%d/%m/%y}" for d in s.index],
                    [{"nome": "carga (ONS)", "valores": [round(float(v), 2) for v in s]}],
                    "% sobre a mesma semana do ano anterior", "Média de 4 semanas. A carga anda com a temperatura.", chave="carga")
    h = X.index[X.index >= X.index[-1] - pd.DateOffset(months=35)]
    nm = {pd.Timestamp(n["mes"] + "-01"): n["ibc"] for n in nc}
    g2 = fs.grafico("IBC-Br e nowcast", [f"{m:%m/%y}" for m in h], [
        {"nome": "IBC-Br", "valores": [None if not np.isfinite(X["ibc"].get(m, np.nan)) else round(float(X["ibc"][m]), 2) for m in h]},
        {"nome": "nowcast", "valores": [round(nm[m], 2) if m in nm else (round(float(X["ibc"][m]), 2) if m == ult_ibc else None) for m in h],
         "cor": "#c2571a", "estilo": "tracejado"},
        {"nome": "diesel", "valores": [None if not np.isfinite(X["diesel"].get(m, np.nan)) else round(float(X["diesel"][m]), 2) for m in h],
         "cor": "#9aa0a3", "estilo": "pontos"},
    ], "% sobre o mesmo mês do ano anterior", chave="ibc")
    resumo = [f"IBC-Br de {nc[0]['mes']}: {_br(nc[0]['ibc'], 1, True)}% sobre o ano anterior ({nc[0]['modelo']})" if nc else
              f"Sem meses a prever depois do IBC-Br de {ult_ibc:%m/%Y}"]
    if R["trimestre"]:
        resumo.append(f"IBC-Br do {R['trimestre']['trimestre']}: {_br(R['trimestre']['ibc'], 1, True)}% sobre o mesmo trimestre do ano anterior")
    if len(dif):
        resumo.append(f"Difusão de {dif.iloc[-1]:.0f}% em {dif.index[-1]:%m/%Y}; carga de energia {_br(float(s.iloc[-1]), 1, True)}% "
                      f"na semana de {s.index[-1]:%d/%m}")
    chave = {k: f"{D['mensal'][k].dropna().index[-1]:%Y-%m}" for k in ("ibc", "diesel", "veiculos", "emplacamentos")}
    chave["carga"] = f"{s.index[-1]:%Y-%m-%d}"
    ident = f"{D['carga_diaria'].index[-1]:%Y-%m-%d}"
    return fs.edicao(ficha, ident, "independente", chave, resumo, [tab_n, tab_i, tab_d], [g2, g1], avaliacao, [],
                     fdados.informacao({k: D["mensal"][k].dropna() for k in ("ibc", "diesel", "otto", "veiculos", "emplacamentos")}
                                       | {"carga_diaria": D["carga_diaria"]}),
                     {k: str(v) for k, v in D["fontes"].items()}, [],
                     {"nowcast": nc, "trimestre": R["trimestre"], "avaliacao": av,
                      "difusao": {f"{m:%Y-%m}": round(float(dif[m]), 1) for m in dif.index[-12:]}},
                     origem=f"dados até {ident}")


def main(argv=None):
    """Roda o satélite e grava a edição.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando (`fpas.satelite.argumentos`).

    Returns
    -------
    int
        Código de saída.
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    a = fs.argumentos(ficha["nome"], ficha).parse_args(argv)
    D = am.coleta()
    fs.gravar(PASTA_SAT, editar(calcular(D), D, ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

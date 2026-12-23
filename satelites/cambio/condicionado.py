"""Modo condicionado do satélite de câmbio: o câmbio real de equilíbrio (BEER)
com as premissas da projeção da casa.

Responde se o câmbio da casa é coerente com a Selic, o PIB e a inflação da
própria casa: projeta os fundamentos do BEER com a rodada vigente, mostra
quanto cada um move o equilíbrio e compara a trajetória que ele implica com o
câmbio da casa. A trajetória central usa o juro real e os ativos externos; a
produtividade projetada fica como sensibilidade, porque foi ela que piorou o
BEER fora da amostra. É só conferência: **não sugere tunes** (ADR 0059), porque
fundamentos projetados não melhoraram o BEER fora da amostra e porque a
sugestão fecharia um ciclo casa → câmbio → casa. Pelo mesmo motivo, as
transações correntes vêm da edição independente do satélite de contas
externas, que não lê o câmbio da casa.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import satelite as fs

from . import projecao as pj

CENTRAL = ("nfa", "rdif", "tot")
"""Fundamentos que movem a trajetória central; a produtividade fica como sensibilidade."""

AVALIACAO = [["Parados (em uso)", 14.65, 20.64], ["Realizados (teto do ganho)", 13.88, 18.98],
             ["Juro real e ativos externos projetados", 14.63, 21.44], ["Também a produtividade projetada", 15.69, 25.61]]
"""RMSE fora da amostra do log do câmbio, %, em 4 e 8 trimestres (`analises.teste_cambio_7a`, 23/12/2026)."""

CONTAS_EXTERNAS = Path(__file__).resolve().parent.parent / "contas_externas" / "saida" / "ultima.json"
"""Edição independente do satélite de contas externas."""


def _log(v):
    return 100 * np.log1p(np.asarray(v, float) / 100)


def macro_da_casa(casa, o, n):
    """Premissas do BEER na projeção da casa, em taxa contínua.

    Parameters
    ----------
    casa : dict
        Resultado congelado (``trimestres_proj`` e ``projecao``, % a.a. comum).
    o : pandas.Period
        Último trimestre observado dos fundamentos.
    n : int
        Trimestres depois de `o`.

    Returns
    -------
    pandas.DataFrame
        Colunas de `projecao.fundamentos_projetados` (% a.a. contínua) e ``S``
        (R$/US$), de ``o + 1`` a ``o + n``; o último trimestre da casa vale
        dali em diante.

    Raises
    ------
    ValueError
        Se a casa começar depois de ``o + 1``.
    """
    p = casa["projecao"]
    idx = pd.PeriodIndex(casa["trimestres_proj"], freq="Q")
    if idx[0] > o + 1:
        raise ValueError(f"a casa começa em {idx[0]}, depois de {o + 1}")
    c = pd.DataFrame({v: _log(p[v]) for v in ("RS", "RS_RW", "DLA_GDP", "DLA_CPI_RW", "D4L_CPI")}, index=idx)
    c["S"] = np.asarray(p["S"], float)
    c = c.reindex(pd.period_range(idx[0], max(idx[-1], o + n) + 4, freq="Q")).ffill()
    c["PI12"] = c["D4L_CPI"].shift(-4)
    c["PI12_RW"] = c["DLA_CPI_RW"].rolling(4).mean().shift(-4)
    return c.loc[o + 1: o + n].drop(columns="D4L_CPI")


def ler_transacoes_correntes(o, n, caminho=CONTAS_EXTERNAS):
    """Transações correntes projetadas pela edição independente de contas externas.

    Parameters
    ----------
    o : pandas.Period
        Último trimestre observado dos fundamentos.
    n : int
        Trimestres depois de `o`.
    caminho : pathlib.Path
        Arquivo da edição.

    Returns
    -------
    pandas.Series
        % do PIB em 12 meses, de ``o + 1`` a ``o + n``.
    """
    d = json.loads(Path(caminho).read_text())["dados"]
    s = pd.Series(d["central"]["tc_pib"], index=pd.PeriodIndex(d["trimestres"], freq="Q"), dtype=float)
    idx = pd.period_range(o + 1, o + n, freq="Q")
    return s.reindex(s.index.union(idx)).ffill().bfill().reindex(idx)


def calcular(F, d, ptax, casa, tc=None, h=pj.H):
    """BEER e câmbio implícito com as premissas da casa.

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `projecao.fundamentos`.
    d : dict
        Saída de `projecao.coleta`.
    ptax : pandas.Series
        PTAX diária, R$/US$.
    casa : dict
        Resultado congelado.
    tc : pandas.Series, optional
        Transações correntes, % do PIB (padrão: `ler_transacoes_correntes`).
    h : int, default `projecao.H`
        Trimestres depois do corrente.

    Returns
    -------
    dict
        ``tabela`` (DataFrame por trimestre: ``beer``, com os fundamentos de
        `CENTRAL`, uma coluna de contribuição por fundamento desde o último
        observado, em 100·log, ``s_beer``, ``s_prod`` (com a produtividade
        também), ``s_parado`` e ``s_casa``, em R$/US$), ``ajuste``,
        ``origem`` (dia da PTAX) e ``ultimo_tri``.
    """
    o = F.index.max()
    lp = 100 * np.log(ptax.dropna())
    ls0, d0 = float(lp.iloc[-1]), lp.index[-1]
    q0 = pd.Period(d0, freq="Q")
    n = (q0 + h).ordinal - o.ordinal
    macro = macro_da_casa(casa, o, n)
    tc = ler_transacoes_correntes(o, n) if tc is None else tc
    aj = pj.ajustar_beer(F)
    X = pj.fundamentos_projetados(F, o, macro, tc.values, *pj.tendencias(d, o))
    contrib = (X - X.loc[o]) * pd.Series(aj["beta"])
    hoje = float(pj.beer_dos_fundamentos(aj, X.loc[[o]]).iloc[0])
    beer = hoje + contrib[list(CENTRAL)].sum(axis=1)
    meio = lambda q: q.start_time + (q.end_time - q.start_time) / 2
    qs = pd.period_range(q0 + 1, q0 + h, freq="Q")
    tau = np.array([(meio(q) - d0).days / 365.25 for q in qs])
    dpi = float(F["dpi"].loc[o])
    z0 = float(F["z"].loc[o]) + (ls0 - float(F["ls"].loc[o])) - dpi * (d0 - meio(o)).days / 365.25
    dz1 = float(F["z"].diff().loc[o])
    nominal = lambda b: np.exp((ls0 + pj.trajetoria_beer(aj, z0, b, dz1, h) - z0 + dpi * tau) / 100)
    t = contrib.reindex(qs)
    t.insert(0, "beer", beer.reindex(qs))
    t["s_beer"] = nominal(beer.reindex(pd.period_range(q0, periods=h, freq="Q")).values)
    t["s_prod"] = nominal((beer + contrib["prod"]).reindex(pd.period_range(q0, periods=h, freq="Q")).values)
    t["s_parado"] = nominal(hoje)
    t["s_casa"] = macro["S"].reindex(qs)
    return {"tabela": t, "ajuste": aj, "origem": d0, "ultimo_tri": str(o), "beer_hoje": hoje}


def editar(R, ficha, casa_nome, vintage):
    """Monta a edição condicionada, sem sugestões de tune.

    Parameters
    ----------
    R : dict
        Saída de `calcular`.
    ficha : dict
        Ficha do satélite.
    casa_nome : str
        Resultado congelado usado.
    vintage : str
        Vintage de onde vieram os fundamentos observados.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    t = R["tabela"]
    br = lambda v, k=2: f"{v:.{k}f}".replace(".", ",").replace("-", "−")
    cols = [("rdif", "Juro real"), ("nfa", "Ativos externos"), ("tot", "Termos de troca"), ("prod", "Produtividade (fora do BEER)")]
    lin = [[str(q), float(l["beer"])] + [float(l[c]) for c, _ in cols] for q, l in t.iterrows()]
    t1 = fs.tabela("Câmbio real de equilíbrio com as premissas da casa", ["Trimestre", "BEER"] + [r for _, r in cols], lin,
                   f"100·log, + = depreciação. As colunas de fundamentos são a contribuição de cada um à variação do BEER desde "
                   f"{R['ultimo_tri']} ({br(R['beer_hoje'])}). Selic, inflação, PIB e EUA da casa; transações correntes da edição "
                   "independente de contas externas; termos de troca parados. A produtividade projetada piorou o BEER fora da amostra e "
                   "não entra na coluna BEER.", 2, "beer_casa")
    t2 = fs.tabela("Câmbio da casa e câmbio implícito no BEER", ["Trimestre", "Casa", "BEER com premissas da casa", "BEER parado", "Com produtividade projetada"],
                   [[str(q), float(l["s_casa"]), float(l["s_beer"]), float(l["s_parado"]), float(l["s_prod"])] for q, l in t.iterrows()],
                   f"R$/US$, média do trimestre, a partir da PTAX de {R['origem']:%d/%m/%Y}. Só conferência: não gera sugestão de tune.",
                   3, "cambio_casa")
    g = fs.grafico("Câmbio da casa e BEER com as premissas dela", [str(q) for q in t.index], [
        {"nome": "casa", "valores": [round(float(v), 4) for v in t["s_casa"]]},
        {"nome": "BEER, premissas da casa", "valores": [round(float(v), 4) for v in t["s_beer"]], "cor": "#c2571a"},
        {"nome": "BEER, fundamentos parados", "valores": [round(float(v), 4) for v in t["s_parado"]], "estilo": "tracejado", "cor": "#9aa0a3"},
    ], "R$/US$, média do trimestre", chave="cambio_casa")
    u, q = t.iloc[-1], t.index[-1]
    maior = max(cols[:3], key=lambda c: abs(u[c[0]]))
    resumo = [f"No {q}, câmbio de {br(u['s_casa'])} R$/US$ na casa e de {br(u['s_beer'])} no BEER com as premissas dela "
              f"({br(u['s_parado'])} com os fundamentos parados)",
              f"O equilíbrio vai de {br(R['beer_hoje'], 1)} para {br(u['beer'], 1)} (100·log, + = depreciação); o que mais move: "
              f"{maior[1].lower()} ({br(u[maior[0]], 1)})",
              f"Sensibilidade: com a produtividade projetada também, o câmbio implícito iria a {br(u['s_prod'])}",
              "Conferência de coerência, sem sugestão de tune: projetar os fundamentos não melhorou o BEER fora da amostra"]
    av = fav.resumo("projetar os fundamentos erra menos que mantê-los parados, fora da amostra", "nao_passa", AVALIACAO,
                    ["Fundamentos do BEER", "RMSE 4 tri", "RMSE 8 tri"], "% (log)", "Origens 2012T4–2026T2. Avaliação em analises/teste_cambio_7a.py e no ADR 0059.")
    ult = f"{R['origem']:%Y-%m-%d}"
    return fs.edicao(ficha, ult, "condicionado", {"casa": casa_nome, "vintage_tri": R["ultimo_tri"]}, resumo, [t1, t2], [g], av, [],
                     None, {"Base do QPM": f"vintages/{vintage}/base.csv", "Contas externas": "edição independente do satélite"}, [],
                     {"trimestres": [str(x) for x in t.index], "vintage": vintage,
                      **{c: [round(float(v), 4) for v in t[c]] for c in t.columns}},
                     casa=casa_nome, origem=f"casa {casa_nome}; PTAX até {R['origem']:%d/%m/%Y}")

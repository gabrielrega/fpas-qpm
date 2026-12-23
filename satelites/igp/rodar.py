"""Satélite de commodities e IGPs do FPAS: IC-Br em dólares e em reais e
projeção do IGP-M até dezembro do ano seguinte, no contrato comum dos
satélites (`fpas.satelite`).

Uso: ``python -m satelites.igp.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--forcar]``

- Independente: câmbio e IPCA das medianas do Focus; IC-Br em dólares parado.
- Condicionado: câmbio e IPCA da projeção da casa.

O IGP-M não está no QPM: o satélite não sugere tunes.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import igp_modelo as im

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def calcular(D, modo="independente", casa=None):
    """Estima, avalia e projeta.

    Parameters
    ----------
    D : dict
        Saída de `igp_modelo.coleta`.
    modo : str, default "independente"
        Modo da edição.
    casa : dict, optional
        Resultado congelado (modo condicionado).

    Returns
    -------
    dict
        Base mensal, coeficientes, premissas, IGP-M projetado e avaliação.
    """
    b = im.mensal(D["series"])
    p = im.estimar(b)
    o = b["igpm"].dropna().index[-1]
    meses = [o + k for k in range(1, 13 + (12 - o.month) + 1)]
    if modo == "condicionado" and casa is not None:
        dic, ipca, fx = im.caminhos_casa(b, casa, meses)
    else:
        dic, ipca, fx = im.caminhos(b, D["focus"], meses)
    pr = im.projetar(b, p, dic, ipca)
    return {"b": b, "p": p, "o": o, "meses": meses, "dic": dic, "ipca": ipca, "fx": fx, "igpm": pr, "aval": im.avaliar(b, D["focus12"])}


def editar(R, D, ficha, modo, casa_nome=None):
    """Monta a edição.

    Parameters
    ----------
    R : dict
        Resultados de `calcular`.
    D : dict
        Coleta.
    ficha : dict
        Ficha do satélite.
    modo : str
        Modo da edição.
    casa_nome : str, optional
        Resultado congelado usado no modo condicionado.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    b, o, meses, pr = R["b"], R["o"], R["meses"], R["igpm"]
    origem = f"{o.month:02d}/{o.year}"
    g = b["igpm"].dropna()
    serie = pd.concat([g, pd.Series(pr, index=pd.PeriodIndex(meses, freq="M"))])
    anos = sorted({m.year for m in meses if m.month == 12})
    foc = D["focus"]
    figpm = foc[foc["Indicador"] == "IGP-M"].set_index("DataReferencia")["Mediana"].astype(float)
    lin_a = [[str(a), round(im.acumulado(serie[serie.index.year == a]), 2), float(figpm[a]) if a in figpm.index else None] for a in anos]
    tab_a = fs.tabela("IGP-M no ano", ["Ano", "Projeção", "Focus"], lin_a, "Dezembro sobre dezembro, %.", 2, "anual")
    lin_m = [[str(m), round(float(v), 2), round(float(i), 2), round(float(x), 2)] for m, v, i, x in zip(meses, pr, R["ipca"], R["fx"])]
    tab_m = fs.tabela("IGP-M mensal e premissas", ["Mês", "IGP-M (%)", "IPCA (%)", "Câmbio (R$/US$)"], lin_m,
                      f"IC-Br em dólares parado; câmbio e IPCA {'da casa' if modo == 'condicionado' else 'das medianas do Focus'}.", 2, "mensal")
    p = R["p"]
    lp = p["b0"] + p["b1"]
    tab_p = fs.tabela("Ponte do IGP-M", ["Coeficiente", "Valor"],
                      [["Constante", round(p["c"], 3)], ["IGP-M do mês anterior", round(p["rho"], 3)], ["IC-Br em reais no mês", round(p["b0"], 3)],
                       ["IC-Br em reais no mês anterior", round(p["b1"], 3)], ["IPCA do mês", round(p["gamma"], 3)],
                       ["Repasse de longo prazo do IC-Br", round(lp / (1 - p["rho"]), 3)]],
                      "MQO mensal desde 2005, sem 2020–21.", 3, "ponte")
    # commodities
    lin_c = []
    for k, nome in (("icbr", "IC-Br total"), ("agro", "Agropecuária"), ("metal", "Metal"), ("energia", "Energia")):
        s = b[k].dropna()
        usd = s / b["ptax"].reindex(s.index)
        lin_c.append([nome, round(float(s.iloc[-1]), 1), round(100 * (s.iloc[-1] / s.iloc[-13] - 1), 1),
                      round(100 * (usd.iloc[-1] / usd.iloc[-13] - 1), 1), round(100 * (usd.iloc[-1] / usd.iloc[-4] - 1), 1)])
    tab_c = fs.tabela("Commodities (IC-Br)", ["Índice", "Nível (reais)", "12 meses em reais (%)", "12 meses em dólares (%)", "3 meses em dólares (%)"],
                      lin_c, "Em dólares: índice em reais dividido pela PTAX média do mês.", 1, "commodities")
    pp = D.get("ipp")
    tab_i = [fs.tabela("Preços ao produtor por categoria (IPP)", ["Categoria", f"{pp.index[-1]} (%)", "3 meses (%)", "12 meses (%)"], im.tabela_ipp(pp),
                       "IBGE, porta da fábrica, sem impostos e fretes; não dessazonalizado. Acompanhamento: não melhora a previsão dos bens industriais do IPCA.",
                       2, "ipp")] if pp is not None else []
    av = R["aval"]
    status = "passa" if av["ponte"] is not None and av["ponte"] < av["passeio"] else "nao_passa"
    avaliacao = fav.resumo(ficha["criterio"], status,
                           [["Ponte (premissas da hora)", av["ponte"], av["n"]], ["Passeio aleatório", av["passeio"], av["n"]],
                            ["Focus 12 meses", av["focus"], av["n_focus"]]],
                           ["Projeção", "RMSE (p.p.)", "Origens"], "IGP-M acumulado nos 12 meses seguintes",
                           "Origens mensais desde 2012, sem alvos que passem por 2020–21. A ponte usa só o que se sabia na origem (IC-Br em "
                           "reais parado, IPCA dos últimos 12 meses). O Focus erra menos: o valor do satélite é a coerência com o câmbio e o "
                           "IPCA do cenário, não bater o consenso.")
    h = b.loc[b.index >= o - 59]
    ic12 = 100 * (b["icbr"] / b["icbr"].shift(12) - 1)
    us12 = 100 * (b["icbr_usd"] / b["icbr_usd"].shift(12) - 1)
    g12 = (np.exp(np.log1p(b["igpm"] / 100).rolling(12).sum()) - 1) * 100
    g1 = fs.grafico("IGP-M e commodities em 12 meses", [str(m) for m in h.index], [
        {"nome": "IGP-M", "valores": [None if pd.isna(v) else round(float(v), 2) for v in g12.reindex(h.index)]},
        {"nome": "IC-Br em reais", "valores": [None if pd.isna(v) else round(float(v), 1) for v in ic12.reindex(h.index)], "estilo": "tracejado", "cor": "#c2571a"},
        {"nome": "IC-Br em dólares", "valores": [None if pd.isna(v) else round(float(v), 1) for v in us12.reindex(h.index)], "estilo": "tracejado", "cor": "#7d5fb0"},
    ], "%", "Variação em 12 meses.", chave="igpm_icbr")
    s12 = (np.exp(np.log1p(serie / 100).rolling(12).sum()) - 1) * 100
    hh = s12.loc[o - 23:]
    nproj = len(meses)
    g2 = fs.grafico("IGP-M em 12 meses: realizado e projeção", [str(m) for m in hh.index], [
        {"nome": "realizado", "valores": [round(float(v), 2) for v in hh.iloc[:-nproj]] + [None] * nproj},
        {"nome": "projeção", "valores": [None] * (len(hh) - nproj - 1) + [round(float(v), 2) for v in hh.iloc[-nproj - 1:]], "cor": "#c2571a"},
    ], "%", f"Faixa típica de erro em 12 meses: ±{_br(1.645 * (av['ponte'] or 0))} p.p. (90%).", chave="igpm_12m")

    ult12 = float(s12.loc[o])
    resumo = [f"IGP-M de {_br(float(g.iloc[-1]), 2)}% em {origem}, {_br(ult12, 2)}% em 12 meses; IC-Br {_br(lin_c[0][2])}% em 12 meses em reais "
              f"e {_br(lin_c[0][3])}% em dólares"]
    for a, v, f in lin_a:
        resumo.append(f"IGP-M de {_br(v, 2)}% em {a}" + (f" (Focus {_br(f, 2)}%)" if f is not None else ""))
    if modo == "condicionado":
        resumo.append(f"Condicionado ao câmbio e ao IPCA da projeção da casa ({casa_nome}).")
    avisos = []
    if "indisponível" in D["fontes"].get("focus", "") and modo == "independente":
        avisos.append("Focus indisponível: câmbio parado e IPCA dos últimos 12 meses.")
    chave = {"mes": origem, "focus": str(foc["Data"].max()) if len(foc) else None, "casa": casa_nome}
    return fs.edicao(
        ficha, f"{o.year}-{o.month:02d}", modo, chave, resumo, [tab_a, tab_m, tab_c, *tab_i, tab_p], [g1, g2], avaliacao, [],
        fdados.informacao(D["series"]), {k: str(v) for k, v in D["fontes"].items()}, avisos,
        {"meses": [str(m) for m in meses], "igpm": [round(float(v), 3) for v in pr], "anual": {str(a): v for a, v, _ in lin_a},
         "ponte": R["p"], "avaliacao": av},
        casa=casa_nome, origem=f"IGP-M até {origem}")


def main(argv=None):
    """Roda o satélite de commodities e IGPs e grava a edição.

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
    D = im.coleta()
    casa = casa_nome = None
    if a.modo == "condicionado":
        casa, casa_nome = fs.casa_vigente(a.casa)
    fs.gravar(PASTA_SAT, editar(calcular(D, a.modo, casa), D, ficha, a.modo, casa_nome), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

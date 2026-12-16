"""Satélite de contas externas do FPAS: balança comercial, transações
correntes, investimento direto e necessidade de financiamento externo até o
4º trimestre de dois anos à frente, com sensibilidade a câmbio, atividade e commodities, no
contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.contas_externas.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--forcar]``

- Independente: câmbio, PIB e IPCA das medianas do Focus.
- Condicionado: câmbio, PIB e IPCA da projeção da casa.

Sem tunes: as contas externas não estão no QPM; a edição alimenta o bloco a
jusante `blocos.contas_externas`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from blocos import contas_externas as bce
from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import ce_modelo as cm

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def _q(q):
    return f"{q.year}T{q.quarter}"


def premissas(b, tri, focus=None, casa=None):
    """Atividade, câmbio e PIB nominal por trimestre.

    Parameters
    ----------
    b : pandas.DataFrame
        Base de `ce_modelo.trimestral`.
    tri : list of pandas.Period
        Trimestres projetados.
    focus : pandas.DataFrame, optional
        Medianas anuais do Focus (modo independente): PIB e IPCA do ano;
        câmbio de fim de ano interpolado entre a última média trimestral e os
        4º trimestres.
    casa : dict, optional
        Resultado congelado (modo condicionado): ``D4L_GDP``, ``D4L_CPI`` e
        ``S``.

    Returns
    -------
    tuple of numpy.ndarray
        ``(dy, fx, gnom)``: crescimento em 4 trimestres (%), câmbio (R$/US$)
        e crescimento do PIB nominal em 4 trimestres (%).
    """
    if casa is not None:
        tp, pr = casa["trimestres_proj"], casa["projecao"]
        pega = lambda v: np.array([pr[v][tp.index(str(q))] if str(q) in tp else pr[v][-1] for q in tri], float)  # noqa: E731
        dy, pi, fx = pega("D4L_GDP"), pega("D4L_CPI"), pega("S")
    else:
        def anual(ind):
            return focus[focus["Indicador"] == ind].set_index("DataReferencia")["Mediana"].astype(float).sort_index()
        fp, fi, fc = anual("PIB Total"), anual("IPCA"), anual("Câmbio")
        dy = np.array([float(fp.get(q.year, fp.iloc[-1])) for q in tri])
        pi = np.array([float(fi.get(q.year, fi.iloc[-1])) for q in tri])
        o = b["fx"].dropna().index[-1]
        x = [o.ordinal] + [pd.Period(f"{a}Q4", "Q").ordinal for a in fc.index if pd.Period(f"{a}Q4", "Q") > o]
        y = [float(b.loc[o, "fx"])] + [float(fc[a]) for a in fc.index if pd.Period(f"{a}Q4", "Q") > o]
        fx = np.array([float(np.interp(q.ordinal, x, y)) for q in tri])
    gnom = ((1 + dy / 100) * (1 + pi / 100) - 1) * 100
    return dy, fx, gnom


def calcular(D, modo="independente", casa=None):
    """Estima, avalia e projeta.

    Parameters
    ----------
    D : dict
        Saída de `ce_modelo.coleta`.
    modo : str, default "independente"
        Modo da edição.
    casa : dict, optional
        Resultado congelado (modo condicionado).

    Returns
    -------
    dict
        Base, coeficientes, ponto de partida, premissas, projeção central,
        sensibilidades e avaliação.
    """
    b = cm.trimestral(D["series"])
    o = b["tc"].dropna().index[-1]
    tri = [o + k for k in range(1, 8 + (4 - o.quarter) + 1)]   # até o 4º trimestre de dois anos à frente
    coef = cm.estimar(b)
    ini = cm.ponto_de_partida(b, o)
    dy, fx, gn = premissas(b, tri, D["focus"], casa if modo == "condicionado" else None)
    central = bce.simular(None, ini, dy, fx, gn)
    base = bce.simular(coef, ini, dy, fx, gn)
    sens = {
        "câmbio 10% mais depreciado": bce.simular(coef, ini, dy, fx * 1.10, gn),
        "PIB 1 p.p. maior": bce.simular(coef, ini, dy + 1, fx, gn + 1),
        "commodities 10% mais caras": bce.simular(coef, ini, dy, fx, gn, np.full(len(tri), ini["icbr"][-1] * 1.10)),
    }
    return {"b": b, "o": o, "tri": tri, "coef": coef, "ini": ini, "dy": dy, "fx": fx, "gn": gn, "central": central,
            "base": base, "sens": sens, "aval": cm.avaliar(b)}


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
    b, o, tri, c = R["b"], R["o"], R["tri"], R["central"]
    origem = _q(o)
    foc = D["focus"]
    fcc = foc[foc["Indicador"] == "Conta corrente"].set_index("DataReferencia")["Mediana"].astype(float)
    fidp = foc[foc["Indicador"] == "Investimento direto no país"].set_index("DataReferencia")["Mediana"].astype(float)
    tcp = cm.tc_pib(b)
    pib_usd = b["pib_brl"] / b["fx"].rolling(4).mean()
    lin = [[f"{_q(o)} (realizado)", round(float(100 * (b["exp"] - b["imp"]).loc[o - 3:o].sum() / pib_usd[o]), 2),
            round(float(tcp[o]), 2), round(float(100 * b["idp"].loc[o - 3:o].sum() / pib_usd[o]), 2),
            round(float(-tcp[o] - 100 * b["idp"].loc[o - 3:o].sum() / pib_usd[o]), 2),
            round(float(b["tc"].loc[o - 3:o].sum() / 1000), 1), None, None]]
    for k, q in enumerate(tri):
        if q.quarter == 4:
            a = q.year
            lin.append([str(a), c["bc_pib"][k], c["tc_pib"][k], c["idp_pib"][k], c["nfe_pib"][k],
                        round(c["tc_pib"][k] * c["pib_usd"][k] / 1e5, 1), float(fcc[a]) if a in fcc.index else None,
                        float(fidp[a]) if a in fidp.index else None])
    tab = fs.tabela("Contas externas (4 trimestres)", ["Período", "Balança de bens (% PIB)", "Transações correntes (% PIB)",
                                                       "Investimento direto (% PIB)", "Necessidade de financiamento (% PIB)",
                                                       "Transações correntes (US$ bi)", "Focus: conta corrente (US$ bi)", "Focus: IDP (US$ bi)"],
                    lin, "Projeção central: cada fluxo repete a razão ao PIB em dólares do mesmo trimestre do ano anterior; o PIB em dólares "
                         f"segue o câmbio e o PIB nominal {'da casa' if modo == 'condicionado' else 'do Focus'}. Necessidade de financiamento = "
                         "− transações correntes − investimento direto.", 2, "anual")
    kf = max(k for k, q in enumerate(tri) if q.quarter == 4)
    lin_s = [[nome, round(s["tc_pib"][kf] - R["base"]["tc_pib"][kf], 2), round(s["bc_pib"][kf] - R["base"]["bc_pib"][kf], 2)]
             for nome, s in R["sens"].items()]
    tab_s = fs.tabela(f"Sensibilidade das transações correntes em {tri[kf].year}", ["Choque", "Transações correntes (p.p. do PIB)",
                                                                                    "Balança de bens (p.p. do PIB)"], lin_s,
                      "Pelas elasticidades de exportações (IC-Br em dólares) e importações (atividade e câmbio), em relação à projeção "
                      "com as mesmas premissas. As elasticidades pioraram a projeção fora da amostra: valem como ordem de grandeza.", 2, "sensibilidade")
    cf = R["coef"]
    tab_c = fs.tabela("Elasticidades", ["Equação", "Coeficiente", "Valor"],
                      [["Exportações", "constante", round(cf["ax"], 2)], ["Exportações", "IC-Br em dólares", round(cf["bx"], 2)],
                       ["Importações", "constante", round(cf["am"], 2)], ["Importações", "atividade (IBC-Br)", round(cf["bm"], 2)],
                       ["Importações", "câmbio", round(cf["cm"], 2)]],
                      f"MQO das variações em 4 trimestres desde 2004, sem 2020–21 (R² {_br(cf['r2x'], 2)} e {_br(cf['r2m'], 2)}).", 2, "elasticidades")
    h = tcp.loc[:o].dropna().iloc[-20:]
    x = [_q(q) for q in h.index] + [_q(q) for q in tri]
    g1 = fs.grafico("Transações correntes em 4 trimestres", x, [
        {"nome": "realizado", "valores": [round(float(v), 2) for v in h] + [None] * len(tri)},
        {"nome": "projeção", "valores": [None] * (len(h) - 1) + [round(float(h.iloc[-1]), 2)] + list(c["tc_pib"]), "cor": "#c2571a"},
        {"nome": "elasticidades", "valores": [None] * (len(h) - 1) + [round(float(h.iloc[-1]), 2)] + list(R["base"]["tc_pib"]),
         "estilo": "tracejado", "cor": "#9aa0a3"},
    ], "% do PIB", "Transações correntes em 4 trimestres sobre o PIB de 12 meses em dólares.", chave="tc")
    av = R["aval"]
    status = "passa" if av[4]["razoes"] is not None and av[4]["razoes"] < av[4]["passeio"] else "nao_passa"
    avaliacao = fav.resumo(ficha["criterio"], status,
                           [[f"{h} trimestres", v["razoes"], v["elasticidades"], v["passeio"], v["n"]] for h, v in av.items()],
                           ["Horizonte", "Razões paradas (central)", "Elasticidades", "Passeio aleatório", "Origens"],
                           "RMSE das transações correntes em % do PIB",
                           "Origens trimestrais desde 2012, condicional à atividade, ao câmbio, ao IC-Br e ao PIB nominal realizados, sem alvos em "
                           "2020–21. As elasticidades erram mais que o passeio aleatório: ficam só na sensibilidade.")
    a0 = tri[kf].year
    resumo = [f"Transações correntes de {_br(float(tcp[o]), 2)}% do PIB em 4 trimestres até {origem} "
              f"(US$ {_br(float(b['tc'].loc[o - 3:o].sum() / 1000), 1)} bi); investimento direto de "
              f"{_br(float(100 * b['idp'].loc[o - 3:o].sum() / pib_usd[o]), 2)}% do PIB"]
    for row in lin[1:]:
        resumo.append(f"{row[0]}: transações correntes de {_br(row[2], 2)}% do PIB (US$ {_br(row[5], 1)} bi"
                      + (f"; Focus US$ {_br(row[6], 1)} bi)" if row[6] is not None else ")"))
    resumo.append(f"Câmbio 10% mais depreciado melhora as transações correntes de {a0} em {_br(lin_s[0][1], 2)} p.p. do PIB pelas elasticidades")
    if modo == "condicionado":
        resumo.append(f"Condicionado ao câmbio, ao PIB e ao IPCA da projeção da casa ({casa_nome}).")
    avisos = []
    if "indisponível" in D["fontes"].get("focus", "") and modo == "independente":
        avisos.append("Focus indisponível: sem premissas para o modo independente.")
    chave = {"tri": str(o), "focus": str(foc["Data"].max()) if len(foc) else None, "casa": casa_nome}
    return fs.edicao(
        ficha, f"{o.year}-T{o.quarter}", modo, chave, resumo, [tab, tab_s, tab_c], [g1], avaliacao, [],
        fdados.informacao(D["series"]), {k: str(v) for k, v in D["fontes"].items()}, avisos,
        {"ultimo": str(o), "coef": R["coef"], "ini": R["ini"], "trimestres": [str(q) for q in tri],
         "central": {k: c[k] for k in ("tc_pib", "bc_pib", "idp_pib", "nfe_pib")}, "avaliacao": {str(k): v for k, v in av.items()}},
        casa=casa_nome, origem=f"balanço de pagamentos até {origem}")


def main(argv=None):
    """Roda o satélite de contas externas e grava a edição.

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
    D = cm.coleta()
    casa = casa_nome = None
    if a.modo == "condicionado":
        casa, casa_nome = fs.casa_vigente(a.casa)
    fs.gravar(PASTA_SAT, editar(calcular(D, a.modo, casa), D, ficha, a.modo, casa_nome), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Satélite fiscal do FPAS: impulso fiscal, primário e dívida bruta nos
próximos oito trimestres, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.fiscal.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--forcar]``

- Independente: hiato projetado por AR(1) do hiato do IBC-Br; Selic, IPCA e
  PIB da dívida pelas medianas anuais do Focus.
- Condicionado: hiato, Selic, IPCA e PIB da projeção da casa vigente.

Edição nova a cada dado fiscal novo (ou casa nova, no condicionado), salvo
com ``--forcar``.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import fiscal_modelo as fm
from . import ponte

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def _q(q):
    return f"{q.year}T{q.quarter}"


def calcular(D, modo="independente", casa=None):
    """Estima, avalia e projeta.

    Parameters
    ----------
    D : dict
        Saída de `fiscal_modelo.coleta`.
    modo : str, default "independente"
        Modo da edição.
    casa : dict, optional
        Resultado congelado (modo condicionado).

    Returns
    -------
    dict
        Base trimestral, ciclo, estrutural, premissas da LDO, projeção do
        primário, avaliação, premissas macro, dívida projetada e ajuste.
    """
    b = fm.trimestral(D["series"])
    cic = fm.ciclo(b)
    est = fm.estrutural(b, cic["c"])
    prem = fm.ler_premissas()
    q0 = b["p"].dropna().index[-1]
    tri = [q0 + k + 1 for k in range(fm.N_TRI)]
    hp = fm.hiato_futuro(b, fm.N_TRI, casa if modo == "condicionado" else None, tri)
    m = D["series"]["nfsp_prim"].dropna()
    p0 = -float(m.iloc[-1]) if pd.Period(pd.Timestamp(m.index[-1]), "M") > q0.asfreq("M", "end") else None
    proj = fm.projetar(b, est, cic["c"], prem, hp, p0=p0)
    aval = fm.avaliar(b, cic["c"])
    ult = {k: float(b[k].dropna().iloc[-1]) for k in ("i", "pi")}
    ult["g"] = float(b["g"].dropna().iloc[-4:].mean())
    i, pi, g = fm.premissas_macro(tri, D["focus"], casa if modo == "condicionado" else None, ult)
    aj = fm.residuo_divida(b)
    div = {c: fm.divida(b, proj[c].values, i, pi, g, aj) for c in ("inercia", "central", "metas")}
    return {"b": b, "ciclo": cic, "est": est, "prem": prem, "proj": proj, "aval": aval, "i": i, "pi": pi, "g": g,
            "ajuste": aj, "div": div, "q0": q0, "tri": tri}


def editar(R, D, ficha, modo, casa_nome=None):
    """Monta a edição.

    Parameters
    ----------
    R : dict
        Resultados de `calcular`.
    D : dict
        Coleta (`fiscal_modelo.coleta`).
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
    b, est, proj, prem, q0 = R["b"], R["est"], R["proj"], R["prem"], R["q0"]
    mes = pd.Timestamp(D["series"]["nfsp_prim"].index[-1])
    origem = f"{mes:%m/%Y}"
    foc = D["focus"]
    fprim = foc[foc["Indicador"] == "Resultado primário"].set_index("DataReferencia")["Mediana"].astype(float)
    fdiv = foc[foc["Indicador"] == "Dívida bruta do governo geral"].set_index("DataReferencia")["Mediana"].astype(float)

    # tabela trimestral
    lin = []
    for k, q in enumerate(proj.index):
        r = proj.loc[q]
        lin.append([_q(q), round(float(r["inercia"]), 2), round(float(r["central"]), 2), round(float(r["metas"]), 2),
                    round(float(r["estrutural"]), 2), round(float(r["ciclico"]), 2), round(float(r["hiato"]), 2),
                    round(float(R["div"]["central"][k]), 1)])
    tab_proj = fs.tabela("Primário e dívida por trimestre", ["Trimestre", "Inércia", "Central", "Metas (LDO)", "Estrutural (central)",
                                                             "Cíclico", "Hiato (%)", "Dívida bruta (central)"], lin,
                         "Primário do setor público consolidado em 12 meses, % do PIB, + = superávit. Central: o estrutural fecha "
                         f"{round(100 * fm.LAMBDA)}% por trimestre da distância até o resultado efetivo projetado na LDO. Dívida bruta do "
                         "governo geral, % do PIB, fim do trimestre.", 2, "trimestres")
    # anual
    anos = sorted({q.year for q in proj.index if q.quarter == 4})
    lin_a = []
    for a in anos:
        q = pd.Period(f"{a}Q4", "Q")
        k = list(proj.index).index(q)
        lin_a.append([str(a), round(float(proj.loc[q, "central"]), 2), round(float(proj.loc[q, "inercia"]), 2),
                      prem["meta_gc"].get(a), round(prem["efetivo_gc"].get(a, np.nan) + prem["efetivo_regionais"].get(a, 0), 2) if a in prem["efetivo_gc"] else None,
                      float(fprim[a]) if a in fprim.index else None, round(float(R["div"]["central"][k]), 1),
                      prem["dbgg"].get(a), float(fdiv[a]) if a in fdiv.index else None])
    tab_a = fs.tabela("Anual (4º trimestre)", ["Ano", "Primário central", "Primário inércia", "Meta do governo central",
                                              "LDO efetivo (consolidado)", "Focus primário", "Dívida central", "Dívida LDO", "Focus dívida"],
                      lin_a, f"% do PIB. Meta com tolerância de ±{_br(prem['tolerancia'], 2)} p.p.; LDO: {prem['fonte']} ({prem['data']}). "
                             "O primário do Focus é o do setor público consolidado.", 2, "anual")
    # impulso histórico
    h = est.loc[:q0].dropna().iloc[-8:]
    tab_imp = fs.tabela("Primário estrutural e impulso fiscal", ["Trimestre", "Observado", "Cíclico", "Estrutural", "Impulso"],
                        [[_q(q), round(float(b.loc[q, "p"]), 2), round(float(r["ciclico"]), 2), round(float(r["estrutural"]), 2),
                          round(float(r["impulso"]), 2)] for q, r in h.iterrows()],
                        f"% do PIB, 12 meses. Cíclico = {_br(R['ciclo']['c'], 2)} × hiato médio de 4 trimestres do IBC-Br. Impulso: queda do "
                        "estrutural em 4 trimestres (+ = expansionista).", 2, "impulso")
    c = R["ciclo"]
    tab_c = fs.tabela("Elasticidade cíclica", ["Estatística", "Valor"],
                      [["Elasticidade (p.p. do PIB por 1% de hiato)", round(c["c"], 3)], ["Erro-padrão", round(c["ep"], 3)],
                       ["R²", round(c["r2"], 3)], ["Trimestres", c["n"]], ["Ajuste médio da dívida (p.p. por trimestre)", round(R["ajuste"], 3)]],
                      "MQO das variações em 4 trimestres do primário e do hiato médio, sem 2020–21. O ajuste da dívida é a média dos "
                      "últimos 12 trimestres do que a conta de r − g com a Selic não explica (taxa implícita abaixo da Selic, câmbio, "
                      "ajustes patrimoniais).", 3, "ciclo")
    tabs = [tab_a, tab_proj, tab_imp, tab_c]

    # gráficos
    hist = b.loc[:q0].dropna(subset=["p"])
    hist = hist[hist.index >= q0 - 31]
    x = [_q(q) for q in hist.index] + [_q(q) for q in proj.index]
    nh, n = len(hist), len(proj)
    vaz = [None] * n
    ult = float(hist["p"].iloc[-1])
    g1 = fs.grafico("Primário do setor público consolidado, 12 meses", x, [
        {"nome": "realizado", "valores": [round(float(v), 2) for v in hist["p"]] + vaz},
        {"nome": "estrutural", "valores": [round(float(v), 2) for v in est.loc[hist.index, "estrutural"]] + vaz, "estilo": "tracejado", "cor": "#7d5fb0"},
        {"nome": "central", "valores": [None] * (nh - 1) + [ult] + [round(float(v), 2) for v in proj["central"]], "cor": "#c2571a",
         "inferior": [None] * nh + [round(float(v - 1.645 * (R["aval"][k + 1]["ciclo"] or 0)), 2) for k, v in enumerate(proj["central"])],
         "superior": [None] * nh + [round(float(v + 1.645 * (R["aval"][k + 1]["ciclo"] or 0)), 2) for k, v in enumerate(proj["central"])]},
        {"nome": "inércia", "valores": [None] * (nh - 1) + [ult] + [round(float(v), 2) for v in proj["inercia"]], "estilo": "tracejado", "cor": "#9aa0a3"},
        {"nome": "LDO (efetivo)", "valores": [None] * nh + [round(float(v), 2) for v in proj["metas"]], "estilo": "pontos", "cor": "#2f7d5b"},
    ], "% do PIB", "Faixa de 90% pelo erro fora da amostra da inércia com ciclo.", chave="primario")
    dh = [round(float(v), 1) for v in hist["d"]]
    g2 = fs.grafico("Dívida bruta do governo geral", x, [
        {"nome": "realizada", "valores": dh + vaz},
        {"nome": "central", "valores": [None] * (nh - 1) + [dh[-1]] + [round(float(v), 1) for v in R["div"]["central"]], "cor": "#c2571a"},
        {"nome": "inércia", "valores": [None] * (nh - 1) + [dh[-1]] + [round(float(v), 1) for v in R["div"]["inercia"]], "estilo": "tracejado", "cor": "#9aa0a3"},
        {"nome": "metas", "valores": [None] * (nh - 1) + [dh[-1]] + [round(float(v), 1) for v in R["div"]["metas"]], "estilo": "tracejado", "cor": "#2f7d5b"},
    ], "% do PIB", "Dinâmica de r − g com a Selic e o ajuste médio dos últimos três anos.", chave="divida")
    g3 = fs.grafico("Impulso fiscal", [_q(q) for q in hist.index],
                    [{"nome": "impulso", "valores": [None if pd.isna(v) else round(float(v), 2) for v in est.loc[hist.index, "impulso"]]}],
                    "p.p. do PIB", "Queda do primário estrutural em 4 trimestres; + = expansionista.", chave="impulso")

    av = R["aval"]
    avaliacao = fav.resumo(ficha["criterio"], "premissa",
                           [[f"{h} {'trimestre' if h == 1 else 'trimestres'}", v["ciclo"], v["inercia"], v["n"]] for h, v in av.items()],
                           ["Horizonte", "Inércia com ciclo", "Inércia", "Origens"], "RMSE do primário em 12 meses, p.p. do PIB",
                           "Pseudo-fora da amostra desde 2012, sem alvos em 2020–21. A âncora da LDO não tem histórico avaliável: o cenário "
                           "central é premissa. O hiato HP usa a amostra toda, o que favorece um pouco a variante com ciclo.")
    q4 = [pd.Period(f"{a}Q4", "Q") for a in anos]
    resumo = [f"Primário em 12 meses de {_br(ult, 2)}% do PIB em {_q(q0)} (estrutural {_br(float(est.loc[q0, 'estrutural']), 2)}%; "
              f"impulso de {_br(float(est.loc[q0, 'impulso']), 2)} p.p. em 4 trimestres)"]
    for q in q4:
        a = q.year
        resumo.append(f"{a}: primário central de {_br(float(proj.loc[q, 'central']), 2)}% do PIB"
                      + (f" (LDO efetivo {_br(prem['efetivo_gc'][a] + prem['efetivo_regionais'].get(a, 0), 2)}%" if a in prem["efetivo_gc"] else " (")
                      + (f"; Focus {_br(float(fprim[a]), 2)}%)" if a in fprim.index else ")")
                      + f"; dívida bruta de {_br(float(R['div']['central'][list(proj.index).index(q)]), 1)}%")
    if modo == "condicionado":
        resumo.append(f"Condicionado ao hiato, à Selic, ao IPCA e ao PIB da projeção da casa ({casa_nome}).")
    informacao = fdados.informacao({k: v for k, v in D["series"].items()})
    fontes = {k: str(v) for k, v in D["fontes"].items()}
    avisos = []
    if "indisponível" in D["fontes"].get("focus", ""):
        avisos.append("Focus indisponível: premissas da dívida com os últimos valores observados.")
    chave = {"mes": origem, "focus": str(foc["Data"].max()) if len(foc) else None, "casa": casa_nome}
    return fs.edicao(
        ficha, origem.replace("/", "-"), modo, chave, resumo, tabs, [g1, g2, g3], avaliacao,
        ponte.sugestoes(proj, {k: {"inercia": v["ciclo"]} for k, v in av.items()}, origem, modo), informacao, fontes, avisos,
        {"ultimo_trimestre": str(q0), "elasticidade": c, "ajuste_divida": R["ajuste"], "lambda": fm.LAMBDA,
         "projecao": {k: [round(float(v), 3) for v in proj[k]] for k in proj.columns},
         "divida": {k: [round(float(v), 2) for v in d] for k, d in R["div"].items()},
         "trimestres": [str(q) for q in proj.index], "premissas_macro": {"i": list(map(float, R["i"])), "pi": list(map(float, R["pi"])), "g": list(map(float, R["g"]))},
         "avaliacao": {str(k): v for k, v in av.items()}},
        casa=casa_nome, origem=f"NFSP até {origem}")


def main(argv=None):
    """Roda o satélite fiscal e grava a edição.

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
    D = fm.coleta()
    casa = casa_nome = None
    if a.modo == "condicionado":
        casa, casa_nome = fs.casa_vigente(a.casa)
    R = calcular(D, a.modo, casa)
    fs.gravar(PASTA_SAT, editar(R, D, ficha, a.modo, casa_nome), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

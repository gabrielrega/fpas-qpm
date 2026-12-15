"""Satélite de crédito e condições financeiras do FPAS: índice de condições
financeiras, a parte dele além da Selic e o spread médio do crédito nos
próximos oito trimestres, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.credito.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--forcar]``

- Independente: Selic pelas medianas anuais do Focus.
- Condicionado: Selic da projeção da casa vigente.

Edição nova a cada dado de crédito novo (ou casa nova, no condicionado),
salvo com ``--forcar``.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import credito_modelo as cm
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
        Saída de `credito_modelo.coleta`.
    modo : str, default "independente"
        Modo da edição.
    casa : dict, optional
        Resultado congelado (modo condicionado), com ``RS``.

    Returns
    -------
    dict
        Base trimestral, ICF, avaliações, repasse, Selic e spread projetados.
    """
    b = cm.trimestral(D["series"])
    I, info = cm.icf(b)
    q0 = b["spr"].dropna().index[-1]
    tri = [q0 + h for h in range(1, cm.N_TRI + 1)]
    if modo == "condicionado" and casa is not None:
        tp, rs = casa["trimestres_proj"], casa["projecao"]["RS"]
        hist = {q: float(b.loc[q, "selic"]) for q in tri if q in b.index and not np.isnan(b.loc[q, "selic"])}
        selic = np.array([hist.get(q, rs[tp.index(str(q))] if str(q) in tp else rs[-1]) for q in tri])
    else:
        ult = b["selic"].dropna()
        selic = cm.selic_focus(D["focus"], tri, (ult.index[-1], float(ult.iloc[-1]))) if len(D["focus"]) else np.full(len(tri), float(ult.iloc[-1]))
        # trimestres já observados ficam com a Selic realizada
        selic = np.array([float(b.loc[q, "selic"]) if q in ult.index else v for q, v in zip(tri, selic)])
    beta = cm.repasse(b)
    spread = cm.projetar_spread(b, selic, beta)
    return {"b": b, "I": I, "info": info, "q0": q0, "tri": tri, "selic": selic, "beta": beta, "spread": spread,
            "av_spread": cm.avaliar_spread(b), "av_hiato": cm.avaliar_hiato(b, I)}


def editar(R, D, ficha, modo, casa_nome=None):
    """Monta a edição.

    Parameters
    ----------
    R : dict
        Resultados de `calcular`.
    D : dict
        Coleta (`credito_modelo.coleta`).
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
    b, I, q0, sp, av = R["b"], R["I"], R["q0"], R["spread"], R["av_spread"]
    mes = pd.Timestamp(D["series"]["spread"].index[-1])
    origem = f"{mes:%m/%Y}"
    ult_i = I.index[-1]

    tab_proj = fs.tabela("Spread projetado", ["Trimestre", "Selic (% a.a.)", "Spread (p.p.)", "Banda de 90%"],
                         [[_q(q), round(float(s), 2), round(float(v), 2),
                           f"{_br(v - 1.645 * (av[k]['modelo'] or 0), 1)} a {_br(v + 1.645 * (av[k]['modelo'] or 0), 1)}"]
                          for k, (q, v, s) in enumerate(zip(sp.index, sp.values, R["selic"]), start=1)],
                         f"Spread médio do crédito, média do trimestre. Selic {'da casa' if modo == 'condicionado' else 'das medianas do Focus'}; "
                         f"repasse de {_br(R['beta'][4], 2)} p.p. de spread por p.p. de Selic em 4 trimestres.", 2, "spread")
    h = I.iloc[-8:]
    tab_icf = fs.tabela("Índice de condições financeiras", ["Trimestre", "Spread", "Inadimplência", "Concessões", "Crédito/PIB", "ICF",
                                                            "Explicado pela Selic", "Além da Selic"],
                        [[_q(q), *(round(float(r[c]), 2) for c in ("spr", "inad", "conc", "cred", "icf", "icf_selic", "icf_alem"))]
                         for q, r in h.iterrows()],
                        "Desvios-padrão desde 2012; + = apertado (concessões e crédito/PIB com o sinal trocado). Pesos: "
                        + ", ".join(f"{k} {_br(v, 2)}" for k, v in R["info"]["pesos"].items())
                        + f"; o primeiro componente explica {_br(100 * R['info']['var'], 0)}% da variância.", 2, "icf")
    ultimos = b.loc[:q0].iloc[-4:]
    tab_dados = fs.tabela("Crédito nos últimos trimestres", ["Trimestre", "Spread (p.p.)", "ICC (% a.a.)", "Inadimplência (%)",
                                                            "Concessões reais (% em 4 tri)", "Crédito/PIB (%)", "Selic (% a.a.)"],
                          [[_q(q), *(round(float(r[c]), 2) for c in ("spr", "icc", "inad", "conc", "cred_pib", "selic"))]
                           for q, r in ultimos.iterrows()], "Médias trimestrais do SGS.", 2, "dados")

    hist = b.loc[:q0, "spr"].dropna().iloc[-24:]
    x = [_q(q) for q in hist.index] + [_q(q) for q in sp.index]
    nh, n = len(hist), len(sp)
    g1 = fs.grafico("Spread médio do crédito", x, [
        {"nome": "realizado", "valores": [round(float(v), 2) for v in hist] + [None] * n},
        {"nome": "projeção", "valores": [None] * (nh - 1) + [round(float(hist.iloc[-1]), 2)] + [round(float(v), 2) for v in sp], "cor": "#c2571a",
         "inferior": [None] * nh + [round(float(v - 1.645 * (av[k + 1]["modelo"] or 0)), 2) for k, v in enumerate(sp)],
         "superior": [None] * nh + [round(float(v + 1.645 * (av[k + 1]["modelo"] or 0)), 2) for k, v in enumerate(sp)]},
    ], "p.p.", "Faixa de 90% pelo erro fora da amostra.", chave="spread")
    hi = I.iloc[-24:]
    g2 = fs.grafico("Condições financeiras", [_q(q) for q in hi.index], [
        {"nome": "ICF", "valores": [round(float(v), 2) for v in hi["icf"]]},
        {"nome": "além da Selic", "valores": [round(float(v), 2) for v in hi["icf_alem"]], "estilo": "tracejado", "cor": "#7d5fb0"},
    ], "desvios-padrão", "+ = apertado.", chave="icf")

    status = "passa" if (av[4]["modelo"] or 9e9) < (av[4]["passeio"] or 0) else "nao_passa"
    avaliacao = fav.resumo(ficha["criterio"], status,
                           [[f"{k} {'trimestre' if k == 1 else 'trimestres'}", v["modelo"], v["passeio"], v["n"]] for k, v in av.items()],
                           ["Horizonte", "Repasse da Selic", "Passeio aleatório", "Origens"], "RMSE do spread, p.p.",
                           "Pseudo-fora da amostra desde 2015, condicional à Selic realizada no horizonte (a projeção usa a Selic do Focus "
                           "ou da casa), sem alvos em 2020–21. O ICF além da Selic não melhorou a previsão do hiato do IBC-Br (RMSE com e sem: "
                           + "; ".join(f"{k} tri {_br(v['icf'] or 0, 2)} e {_br(v['base'] or 0, 2)}" for k, v in R["av_hiato"].items())
                           + "): é um termômetro, não um previsor.")
    resumo = [f"Spread médio de {_br(float(b.loc[q0, 'spr']), 1)} p.p. em {_q(q0)}; condições financeiras "
              f"{'apertadas' if I.loc[ult_i, 'icf'] > 0.5 else 'folgadas' if I.loc[ult_i, 'icf'] < -0.5 else 'neutras'} "
              f"(ICF {_br(float(I.loc[ult_i, 'icf']), 2)} d.p.; além da Selic, {_br(float(I.loc[ult_i, 'icf_alem']), 2)})",
              f"Inadimplência de {_br(float(b.loc[q0, 'inad']), 2)}% e concessões reais {_br(float(b.loc[q0, 'conc']), 1)}% em 4 trimestres",
              f"Spread projetado de {_br(float(sp.iloc[3]), 1)} p.p. em {_q(sp.index[3])} e {_br(float(sp.iloc[-1]), 1)} p.p. em {_q(sp.index[-1])}, "
              f"com a Selic {'da casa' if modo == 'condicionado' else 'do Focus'} indo a {_br(float(R['selic'][-1]), 2)}%"]
    if modo == "condicionado":
        resumo.append(f"Condicionado à Selic da projeção da casa ({casa_nome}).")
    avisos = []
    if "indisponível" in D["fontes"].get("focus", "") and modo == "independente":
        avisos.append("Focus indisponível: Selic constante no último valor observado.")
    chave = {"mes": origem, "focus": str(D["focus"]["Data"].max()) if len(D["focus"]) else None, "casa": casa_nome}
    return fs.edicao(
        ficha, origem.replace("/", "-"), modo, chave, resumo, [tab_proj, tab_icf, tab_dados], [g1, g2], avaliacao,
        ponte.sugestoes(sp, av, origem, modo), fdados.informacao(D["series"]), {k: str(v) for k, v in D["fontes"].items()}, avisos,
        {"ultimo_trimestre": str(q0), "repasse": {str(k): v for k, v in R["beta"].items()}, "selic": list(map(float, R["selic"])),
         "spread": [round(float(v), 3) for v in sp], "trimestres": [str(q) for q in sp.index], "icf": R["info"],
         "avaliacao_spread": {str(k): v for k, v in av.items()}, "avaliacao_hiato": {str(k): v for k, v in R["av_hiato"].items()}},
        casa=casa_nome, origem=f"crédito até {origem}")


def main(argv=None):
    """Roda o satélite de crédito e grava a edição.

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
    R = calcular(D, a.modo, casa)
    fs.gravar(PASTA_SAT, editar(R, D, ficha, a.modo, casa_nome), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

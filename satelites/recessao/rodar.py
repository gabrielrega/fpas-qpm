"""Satélite de risco de recessão do FPAS, no contrato comum dos satélites
(`fpas.satelite`).

Uso: ``python -m satelites.recessao.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import recessao_modelo as rm

PASTA_SAT = Path(__file__).resolve().parent


def _pc(v):
    return f"{100 * v:.0f}%"


def editar(D, ficha):
    """Estima, avalia e monta a edição.

    Parameters
    ----------
    D : dict
        Saída de `recessao_modelo.coleta`.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    X = D["X"]
    at = {h: rm.atual(X, h) for h in rm.MODELOS}
    av = {h: rm.avaliar(X, h) for h in rm.MODELOS}
    nome = {1: "no trimestre seguinte", 4: "em algum dos 4 trimestres seguintes"}
    lin = [[f"Recessão {nome[h]}", at[h]["trimestre"], 100 * at[h]["prob"], 100 * at[h]["freq"]] for h in rm.MODELOS]
    tab = fs.tabela("Probabilidade de recessão", ["Evento", "Com dados de", "Probabilidade (%)", "Frequência histórica (%)"], lin,
                    "Logits estimados com as recessões do Codace desde 1999.", 0, "probabilidade")
    lc = [[f"{h} {'trimestre' if h == 1 else 'trimestres'}", k, v] for h in rm.MODELOS for k, v in at[h]["coef"].items()]
    tab_c = fs.tabela("Coeficientes dos logits", ["Horizonte", "Termo", "Coeficiente"], lc,
                      "pib: crescimento em 4 trimestres, %; confianca: 100·Δ4 log da confiança do consumidor.", 3, "coeficientes")
    ok = all(av[h]["brier"] < av[h]["brier_freq"] for h in rm.MODELOS)
    avaliacao = fav.resumo(ficha["criterio"], "passa" if ok else "nao_passa",
                           [[f"{h} {'trimestre' if h == 1 else 'trimestres'}", av[h]["brier"], av[h]["brier_freq"], av[h]["n"], av[h]["recessoes"]]
                            for h in rm.MODELOS],
                           ["Horizonte", "Brier do modelo", "Brier da frequência", "Origens", "Origens com recessão à frente"], "escore de Brier",
                           f"Origens trimestrais desde {rm.INICIO_OOS}; logit reestimado só com os alvos já conhecidos. Com tão poucas "
                           "recessões, o ganho é modesto e incerto.")
    p = av[4]["probs"]
    r = rm.em_recessao(p.index)
    g = fs.grafico("Probabilidade de recessão em 4 trimestres, na hora", [str(q) for q in p.index], [
        {"nome": "probabilidade", "valores": [round(100 * float(v), 1) for v in p]},
        {"nome": "em recessão (Codace)", "valores": [None if pd.isna(v) else 100 * float(v) for v in r], "estilo": "barras", "cor": "#d9dde0"},
    ], "%", "Probabilidade estimada em cada origem só com o que se sabia.", chave="historico")
    resumo = [f"Chance de recessão {nome[h]}: {_pc(at[h]['prob'])} (frequência histórica {_pc(at[h]['freq'])}), com dados de {at[h]['trimestre']}"
              for h in rm.MODELOS]
    chave = {"ultimo": {k: str(X[k].dropna().index[-1]) for k in X}}
    ident = max(at[h]["trimestre"] for h in rm.MODELOS)
    return fs.edicao(ficha, ident, "independente", chave, resumo, [tab, tab_c], [g], avaliacao, [],
                     fdados.informacao({k: X[k].dropna().to_timestamp() for k in X}), {k: str(v) for k, v in D["fontes"].items()}, [],
                     {"atual": at, "avaliacao": {h: {k: v for k, v in a.items() if k != "probs"} for h, a in av.items()}},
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
    fs.gravar(PASTA_SAT, editar(rm.coleta(), ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

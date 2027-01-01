"""Satélite de conjunto de estimativas do hiato do FPAS, no contrato comum dos
satélites (`fpas.satelite`).

Uso: ``python -m satelites.hiato.rodar [--saida DIR] [--forcar]``

Lê a base da vintage mais recente do QPM. Não sugere tunes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import satelite as fs

from . import hiato_modelo as hm

PASTA_SAT = Path(__file__).resolve().parent
RAIZ = PASTA_SAT.parent.parent


def _br(v, d=1, sinal=True):
    t = f"{v:+.{d}f}" if sinal else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−")


def vintage_recente(raiz=RAIZ):
    """Pasta da vintage mais recente.

    Parameters
    ----------
    raiz : pathlib.Path
        Raiz do repositório.

    Returns
    -------
    pathlib.Path
    """
    from qpm import chave_vintage
    vs = sorted((p for p in (raiz / "vintages").glob("*") if (p / "base.csv").exists()), key=lambda p: chave_vintage(p.name))
    return vs[-1]


def assinar(b):
    """Assinatura dos dados do satélite, insensível a ruído de máquina.

    Parameters
    ----------
    b : pandas.DataFrame
        Base do QPM com o capital e a ocupação.

    Returns
    -------
    str
    """
    return hashlib.sha1(b.to_csv(float_format="%.8g").encode()).hexdigest()[:12]


def editar(F, av, vint, ficha, fontes=None, avisos=None, assinatura=None):
    """Monta a edição.

    Parameters
    ----------
    F : pandas.DataFrame
        Saída de `hiato_modelo.medidas` (amostra toda).
    av : dict
        Saída de `hiato_modelo.avaliar`.
    vint : str
        Nome da vintage.
    ficha : dict
        Ficha do satélite.
    fontes : dict, optional
        Fontes do capital e da ocupação.
    avisos : list of str, optional
        Avisos da edição.
    assinatura : str, optional
        Assinatura dos dados usados: a edição só muda com ela, e não a cada
        vintage (padrão, o nome da vintage).

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ult = F.index[-1]
    ul = F.iloc[-6:]
    lin = [[hm.MEDIDAS[k]] + [float(ul[k][q]) for q in ul.index] for k in F]
    lin += [["Mínimo"] + [float(ul.loc[q].min()) for q in ul.index], ["Mediana"] + [float(ul.loc[q].median()) for q in ul.index],
            ["Máximo"] + [float(ul.loc[q].max()) for q in ul.index]]
    tab = fs.tabela("Hiato do produto por medida", ["Medida"] + [str(q) for q in ul.index], lin,
                    "%, com a base da vintage mais recente. Utilização da capacidade e desemprego na escala do hiato pela regressão no hiato HP.",
                    2, "medidas")
    tab_r = fs.tabela("Revisão das medidas", ["Medida", "Revisão RMS (p.p.)", "Correlação na hora × final"],
                      [[l[0], l[4], l[5]] for l in av["tabela"]],
                      f"Medida calculada só com os dados até cada origem desde {hm.INICIO_OOS} contra a calculada com a amostra toda.", 2, "revisao")
    q = [l for l in av["tabela"] if l[0] == hm.MEDIDAS["qpm"]][0]
    status = "passa" if q[1] is not None and q[1] < q[2] else "nao_passa"
    avaliacao = fav.resumo(ficha["criterio"], status, [[l[0], l[1], l[2], l[3], l[6]] for l in av["tabela"]],
                           ["Medida", "RMSE", "RMSE média", "p (DM)", "Origens"], "p.p. da variação do núcleo em 4 trimestres",
                           "Núcleo em 12 meses aproximado pela média de 4 trimestres da variação anualizada; regressão do alvo no hiato "
                           "na hora com os alvos já conhecidos em cada origem; sem origens ou alvos em 2020–21.")
    h = F.loc[F.index >= pd.Period("2015Q1", freq="Q")]
    xs = [str(x) for x in h.index]
    cores = {"qpm": "#1f3a5f", "qpm_uni": "#2f6fa8", "hp": "#9aa0a3", "nuci": "#c2571a", "desemprego": "#3c8d5a", "funcao": "#7d5fb0"}
    series = [{"nome": hm.MEDIDAS[k], "valores": [round(float(v), 2) for v in h[k]], "cor": cores[k],
               **({} if k == "qpm" else {"estilo": "tracejado"})} for k in F]
    series.append({"nome": "faixa", "valores": [None] * len(h), "inferior": [round(float(v), 2) for v in h.min(axis=1)],
                   "superior": [round(float(v), 2) for v in h.max(axis=1)], "cor": "#d9dde0"})
    g = fs.grafico("Hiato do produto por medida", xs, series, "%", chave="medidas")
    u = F.loc[ult]
    resumo = [f"Hiato do {ult}: QPM {_br(u['qpm'])}%; faixa de {_br(u.min())}% ({hm.MEDIDAS[u.idxmin()]}) a {_br(u.max())}% "
              f"({hm.MEDIDAS[u.idxmax()]}); mediana {_br(u.median())}%",
              f"O QPM está {'dentro' if u.min() <= u['qpm'] <= u.max() else 'fora'} da faixa e "
              f"{_br(u['qpm'] - u.median())} p.p. da mediana",
              f"Revisão RMS do hiato do QPM entre a hora e a amostra toda: {_br(q[4], 2, False)} p.p."]
    return fs.edicao(ficha, vint, "independente", {"dados": assinatura or vint}, resumo, [tab, tab_r], [g], avaliacao, [],
                     {"vintage": {"ultimo": str(ult), "n": len(F), "hash": assinatura or vint}}, {"Base do QPM": "base.csv da vintage mais recente", **(fontes or {})}, avisos or [],
                     {"ultimo": str(ult), "medidas": {k: [round(float(v), 3) for v in F[k].iloc[-12:]] for k in F},
                      "trimestres": [str(x) for x in F.index[-12:]], "avaliacao": av["tabela"]},
                     origem=f"vintage {vint}")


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
    from qpm import motor
    ficha = fs.ler_ficha(PASTA_SAT)
    a = fs.argumentos(ficha["nome"], ficha).parse_args(argv)
    v = vintage_recente()
    b = hm.ler_base(v / "base.csv")
    sol = motor.resolver(motor.ler_modelo())
    fontes, avisos = {}, []
    try:
        fp, fontes = hm.fatores()
        b = b.join(fp)
    except Exception as e:  # noqa: BLE001 — as outras medidas só dependem da vintage
        avisos.append(f"Função de produção de fora: dados indisponíveis ({e}).")
    fs.gravar(PASTA_SAT, editar(hm.medidas(b, sol), hm.avaliar(b, sol), v.name, ficha, fontes, avisos, assinar(b)), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

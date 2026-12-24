"""Satélite de alimentos do FPAS, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.alimentos.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from fpas import dados as fdados
from fpas import satelite as fs
from satelites import precos_comum as pc

from . import alimentos_modelo as am

PASTA_SAT = Path(__file__).resolve().parent


def editar(d, ficha, ref=None, safra=None, ed=None):
    """Estima, avalia, projeta e monta a edição.

    Parameters
    ----------
    d : dict
        Saída de `alimentos_modelo.coleta`.
    ficha : dict
        Ficha do satélite.
    ref : dict, optional
        Projeções do satélite de IPCA (`satelites.precos_comum.grupo_no_satelite_ipca`).
    safra : tuple, optional
        Saída de `alimentos_modelo.safra_de_mesa`.
    ed : dict, optional
        Saída de `satelites.precos_comum.edicao_ipca`.

    Returns
    -------
    dict
        Edição no formato comum.
    """
    q = am.trimestral(d).dropna(subset=["alim"])
    o = q.index[-1]
    prev, coef = am.prever(q, d["agro"], o)
    av = pc.avaliar(q["alim"], lambda t: am.prever(q, d["agro"], t)[0], ref)
    br = lambda v, c=1: f"{v:+.{c}f}".replace(".", ",").replace("-", "−")  # noqa: E731
    a = d["agro"].dropna()
    v12, v3 = 100 * (a.iloc[-1] / a.iloc[-13] - 1), 100 * (a.iloc[-1] / a.iloc[-4] - 1)
    rep = sum(v for k, v in coef.items() if k.startswith("dl_agro"))
    resumo = [f"Commodities agrícolas em reais: {br(v3)}% em 3 meses e {br(v12)}% em 12 meses, até {a.index[-1]:%m/%Y}"]
    extra = []
    if safra:
        mes, tot, lav = safra
        from satelites.safra.safra_modelo import ROTULOS
        resumo.append(f"Safra das lavouras de mesa: {br(tot)}% sobre o ano anterior no LSPA de {mes}")
        extra.append(fs.tabela("Produção das lavouras de mesa", ["Lavoura", "Variação no ano (%)"],
                               [[ROTULOS[k], float(v)] for k, v in lav.sort_values().items()],
                               f"LSPA de {mes}. Contexto: não entra na equação, porque não melhorou a previsão.", 1, "safra"))
    s = a.iloc[-60:]
    g = fs.grafico("IC-Br agropecuária em reais", [f"{x:%Y-%m}" for x in s.index],
                   [{"nome": "IC-Br agro (R$)", "valores": [round(float(v), 1) for v in s]}], "índice", chave="icbr")
    return pc.montar(ficha, "alim", q["alim"], d["grupos"], prev, av, ed, extra, [g], resumo,
                     fdados.informacao({**d["grupos"], "icbr_agro": d["agro"]}), d["fontes"], [],
                     {"coeficientes": {k: round(v, 4) for k, v in coef.items()}},
                     f"Repasse das commodities: {br(rep, 2)} p.p. por p.p. somado em três trimestres; IC-Br parado no último mês.", sugerir=False)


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
    d = am.coleta()
    q = am.trimestral(d)
    ref = pc.grupo_no_satelite_ipca(pc.base_ipca(), "alim", q.index[q.index >= pd.Period(pc.INICIO_OOS, freq="Q")])
    try:
        from satelites.safra import safra_modelo as sm
        s = sm.coleta()
        safra = am.safra_de_mesa(s["lspa"], s["pam"])
    except Exception as e:  # noqa: BLE001 — a safra é só contexto
        print(f"sem o LSPA: {e}")
        safra = None
    fs.gravar(PASTA_SAT, editar(d, ficha, ref, safra, pc.edicao_ipca(d["grupos"])), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

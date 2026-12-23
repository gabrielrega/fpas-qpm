"""Satélite de economia global além dos EUA do FPAS, no contrato comum dos
satélites (`fpas.satelite`).

Uso: ``python -m satelites.mundo.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import mundo_modelo as gm

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1):
    return f"{v:+.{d}f}".replace(".", ",").replace("-", "−")


def editar(D, ficha, ano=None):
    """Monta a edição.

    Parameters
    ----------
    D : dict
        Saída de `mundo_modelo.coleta`.
    ficha : dict
        Ficha do satélite.
    ano : int, optional
        Ano corrente (padrão, o de hoje).

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ano = ano or date.today().year
    anos = [a for a in range(ano - 1, ano + 3)]
    tabs = []
    for ind, nome in gm.INDICADORES.items():
        if ind not in D["fmi"]:
            continue
        t = D["fmi"][ind]
        lin = [[gm.PAISES[p]] + [None if a not in t.index or t.loc[a, p] != t.loc[a, p] else float(t.loc[a, p]) for a in anos]
               for p in gm.PAISES]
        tabs.append(fs.tabela(f"{nome.split(' (')[0]}: FMI", ["Economia"] + [str(a) for a in anos], lin,
                              f"{nome}; {ano - 1} realizado ou estimado pelo FMI.", 1, ind.lower()))
    r = gm.recentes(D["series"])
    tab_r = fs.tabela("Área do euro: dados recentes", ["Indicador", "Período", "Valor (%)"], [
        ["PIB real, trimestral anualizado", r["pib"]["periodo"], r["pib"]["tri_anualizado"]],
        ["PIB real, em 4 trimestres", r["pib"]["periodo"], r["pib"]["anual"]],
        ["HICP, 12 meses", r["hicp"]["periodo"], r["hicp"]["doze_meses"]],
        ["Taxa de depósito do BCE", r["deposito"]["data"], r["deposito"]["taxa"]]], "FRED.", 2, "area_euro")
    ch = D.get("china") or {}
    tab_c = [fs.tabela("China: dados recentes", ["Indicador", "Período", "Valor (%)", "Anterior (%)"],
                       [[gm.CHINA[k][2], str(s.index[-1].to_period(gm.CHINA[k][0])), float(s.iloc[-1]), float(s.iloc[-2])] for k, s in ch.items()],
                       "OCDE. Variação sobre o mesmo período do ano anterior.", 1, "china")] if ch else []
    graf = []
    resumo = []
    if "NGDP_RPCH" in D["fmi"]:
        g = D["fmi"]["NGDP_RPCH"]
        xs = [str(a) for a in g.index if ano - 10 <= a <= ano + 2]
        graf.append(fs.grafico("PIB real: FMI", xs, [{"nome": gm.PAISES[p], "valores": [None if g.loc[int(a), p] != g.loc[int(a), p] else round(float(g.loc[int(a), p]), 2) for a in xs]}
                                                     for p in gm.PAISES], "% no ano", f"De {ano} em diante, projeção do WEO.", chave="pib"))
        v = lambda p, a: g.loc[a, p] if a in g.index else float("nan")
        resumo.append(f"FMI: China {_br(v('CHN', ano))}% em {ano} e {_br(v('CHN', ano + 1))}% em {ano + 1}; área do euro "
                      f"{_br(v('EURO', ano))}% e {_br(v('EURO', ano + 1))}%; mundo {_br(v('WEOWORLD', ano + 1))}% em {ano + 1}")
    resumo.append(f"Área do euro: PIB {_br(r['pib']['anual'])}% em 4 trimestres ({r['pib']['periodo']}), HICP {_br(r['hicp']['doze_meses'])}% "
                  f"em 12 meses ({r['hicp']['periodo']}), depósito do BCE em {r['deposito']['taxa']:.2f}%".replace(".", ",", 1))
    if "pib" in ch:
        resumo.append(f"China: PIB {_br(ch['pib'].iloc[-1])}% em 4 trimestres ({ch['pib'].index[-1].to_period('Q')}), exportações "
                      f"{_br(ch['exportacoes'].iloc[-1])}% em 12 meses ({ch['exportacoes'].index[-1]:%Y-%m})")
    chave = {"fmi": {ind: round(float(D["fmi"][ind].fillna(0).sum().sum()), 3) for ind in D["fmi"]},
             "pib": r["pib"]["periodo"], "hicp": r["hicp"]["periodo"], "deposito": r["deposito"]["data"],
             "china": {k: str(s.index[-1].date()) for k, s in ch.items()}}
    avaliacao = fav.resumo(ficha["criterio"], "premissa", [], ["Fonte"], "—", "Premissas oficiais do FMI; dados recentes do FRED.")
    return fs.edicao(ficha, r["deposito"]["data"], "independente", chave, resumo, tabs + tab_c + [tab_r], graf, avaliacao, [],
                     fdados.informacao(D["series"]), {k: str(x) for k, x in D["fontes"].items()}, D.get("avisos", []),
                     {"fmi": {ind: {gm.PAISES[p]: {str(a): (None if D["fmi"][ind].loc[a, p] != D["fmi"][ind].loc[a, p] else float(D["fmi"][ind].loc[a, p]))
                                                   for a in anos if a in D["fmi"][ind].index} for p in gm.PAISES} for ind in D["fmi"]},
                      "area_euro": r}, origem=f"dados até {r['deposito']['data']}")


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
    fs.gravar(PASTA_SAT, editar(gm.coleta(), ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Satélite de administrados do FPAS, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.administrados.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from blocos.inflacao_grupos import trimestral
from fpas import dados as fdados
from fpas import satelite as fs
from satelites import precos_comum as pc

from . import administrados_modelo as am

PASTA_SAT = Path(__file__).resolve().parent
ALIMENTOS = PASTA_SAT.parent / "alimentos" / "saida" / "ultima.json"
"""Edição do satélite de alimentos usada na sugestão."""


def editar(d, ficha, ref=None, ed=None, outro=None):
    """Projeta os itens, avalia e monta a edição.

    Parameters
    ----------
    d : dict
        Saída de `administrados_modelo.coleta`.
    ficha : dict
        Ficha do satélite.
    ref : dict, optional
        Administrados no satélite de IPCA por origem
        (`satelites.precos_comum.grupo_no_satelite_ipca`).
    ed : dict, optional
        Saída de `satelites.precos_comum.edicao_ipca`.
    outro : dict, optional
        Alimentação no domicílio (`satelites.precos_comum.outro_grupo`).

    Returns
    -------
    dict
        Edição no formato comum.
    """
    v, w = am.itens_completos(d)
    real = trimestral({"adm": d["grupos"]["adm"]})["adm"]
    q, m = real.index[-1], v.dropna().index[-1]
    av = pc.avaliar(real, lambda t: am.prever(d, v, w, t), ref, am.INICIO_OOS)
    # meses já divulgados do trimestre em curso mais a projeção dos itens
    n = 3 * pc.H - (m - q.asfreq("M", "end")).n
    p = am.projetar_itens(d, v, m, max(n, 13), em_curso=True)
    adm = am.agregar(p, w.loc[m])
    a = d["grupos"]["adm"].dropna()
    obs = a[a.index.to_period("Q") > q]
    obs.index = obs.index.to_period("M")
    prev = am.trimestres(pd.concat([obs, adm.iloc[:n]]), a)
    br = lambda x, c=1: f"{x:+.{c}f}".replace(".", ",").replace("-", "−")  # noqa: E731
    anos = [m.year, m.year + 1]
    s = pd.concat([v, p])
    ac = {k: {y: float((np.prod(1 + s[k][s.index.year == y] / 100) - 1) * 100) for y in anos if (s.index.year == y).sum() >= 12} for k in s}
    tot = pd.concat([pd.Series(a.values, index=a.index.to_period("M")), adm])
    ta = {y: float((np.prod(1 + tot[tot.index.year == y] / 100) - 1) * 100) for y in anos if (tot.index.year == y).sum() >= 12}
    t1 = fs.tabela("Administrados por item", ["Item", "Peso no IPCA (%)", f"{p.index[0]} (%)", f"{p.index[1]} (%)", f"{p.index[2]} (%)"]
                   + [f"{y} (%)" for y in ta],
                   [[am.ROTULOS[k], float(w.loc[m, k]), *[float(x) for x in p[k].iloc[:3]], *[ac[k][y] for y in ta]] for k in p]
                   + [["Administrados", float(w.loc[m].sum()), *[float(x) for x in adm.iloc[:3]], *[ta[y] for y in ta]]],
                   "Variação no mês e dezembro sobre dezembro, com o realizado e a projeção.", 2, "itens")
    t2 = fs.tabela("Teto da ANS para planos individuais", ["Ano (maio a abril)", "Reajuste (%)"], [[str(k), x] for k, x in list(am.ANS.items())[-5:]],
                   "Contexto: o IBGE dilui o reajuste em parcelas mensais, e a maioria dos planos é coletiva.", 2, "ans")
    d12 = ((1 + tot / 100).rolling(12).apply(np.prod, raw=True) - 1) * 100
    x = d12.loc[m - 35:]
    g = fs.grafico("Administrados em 12 meses", [str(t) for t in x.index], [
        {"nome": "observado", "valores": [round(float(z), 2) if t <= m else None for t, z in x.items()]},
        {"nome": "projeção", "valores": [round(float(z), 2) if t >= m else None for t, z in x.items()], "estilo": "tracejado"}], "%", chave="doze_meses")
    resumo = [f"Administrados: {' e '.join(f'{br(z)}% em {y}' for y, z in ta.items())}",
              f"Em {p.index[0]}: energia elétrica {br(float(p['energia'].iloc[0]))}%, gasolina {br(float(p['gasolina'].iloc[0]))}%"]
    prev_ = np.array(prev[: pc.H])
    # o trimestre em curso já traz os meses divulgados: não refazer em `montar`
    grupos = dict(d["grupos"])
    e = pc.montar(ficha, "adm", real, grupos, prev_, av, ed, [t1, t2], [g], resumo,
                  fdados.informacao({**grupos, **{k: v[k].dropna().to_timestamp() for k in am.ITENS}}), d["fontes"], [],
                  {"itens": {k: [round(float(z), 3) for z in p[k]] for k in p}, "meses": [str(t) for t in p.index],
                   "administrados": [round(float(z), 3) for z in adm], "anual": {str(k): round(z, 2) for k, z in ta.items()}},
                  "Soma dos itens com reajuste conhecido.", "Origens desde 2014T4, com o que se sabia de bandeira e preço de produtor.",
                  em_curso=False,
                  chave_extra={"produtor": str(max(s.dropna().index[-1] for s in d["produtor"].values()).date()),
                               "bandeira": str(d["energia"]["dband"].where(d["energia"]["conhecida"]).last_valid_index()),
                               "alimentos": outro["prev"] if outro else None}, outro=outro)
    return e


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
    ult = d["grupos"]["adm"].dropna().index[-1].to_period("Q")
    ref = pc.grupo_no_satelite_ipca(pc.base_ipca(), "adm", pd.period_range(am.INICIO_OOS, ult, freq="Q"))
    ed = pc.edicao_ipca(d["grupos"])
    mes = f"{d['grupos']['adm'].dropna().index[-1]:%Y-%m}"
    outro = pc.outro_grupo("alim", ALIMENTOS, mes, ed["edicao"] if ed else None)
    fs.gravar(PASTA_SAT, editar(d, ficha, ref, ed, outro), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

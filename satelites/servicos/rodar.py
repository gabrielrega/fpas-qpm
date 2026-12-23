"""Satélite de serviços e salários do FPAS, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.servicos.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpas import dados as fdados
from fpas import satelite as fs
from satelites import precos_comum as pc

from . import servicos_modelo as sm

PASTA_SAT = Path(__file__).resolve().parent


def editar(d, ficha, ref=None, ed=None):
    """Estima, avalia, projeta e monta a edição.

    Parameters
    ----------
    d : dict
        Saída de `servicos_modelo.coleta`.
    ficha : dict
        Ficha do satélite.
    ref : dict, optional
        Serviços no satélite de IPCA por origem
        (`satelites.precos_comum.grupo_no_satelite_ipca`).
    ed : dict, optional
        Saída de `satelites.precos_comum.edicao_ipca`.

    Returns
    -------
    dict
        Edição no formato comum.
    """
    q = sm.trimestral(d).dropna(subset=["serv"])
    o = q.index[-1]
    ref = ref or {}
    ph, coef = sm.phillips(q, o)
    sat = ref.get(o)
    if sat is not None and ed:      # depois do trimestre em curso, a edição mais recente do satélite de IPCA
        sat = np.array([sat[0]] + [float(ed["grupos"]["serv"].get(o + k + 1, sat[k])) for k in range(1, pc.H)])
    prev = sm.combinar(ph, sat)
    av = pc.avaliar(q["serv"], lambda t: sm.combinar(sm.phillips(q, t)[0], ref.get(t)), ref)
    so = pc.avaliar(q["serv"], lambda t: sm.phillips(q, t)[0], ref)
    br = lambda v, c=1: f"{v:.{c}f}".replace(".", ",").replace("-", "−")  # noqa: E731
    lin = [[sm.ROTULOS_X[x], float(q[x].dropna().iloc[-1]), coef[f"{x}({-l[0]})" if l[0] else x]] for x, l in sm.XS.items()]
    t1 = fs.tabela("O que move os serviços", ["Explicativa", "Último valor", "Coeficiente"], lin,
                   f"Inércia de um trimestre: {br(coef['serv(-1)'], 2)}. Explicativas paradas no último valor na projeção.", 2, "explicativas")
    t2 = fs.tabela("As duas projeções", ["Trimestre", "Curva de Phillips (%)", "Satélite de IPCA (%)"],
                   [[str(o + k + 1), float(ph[k]), None if sat is None else float(sat[k])] for k in range(pc.H)],
                   f"No trimestre em curso, as duas partem do último trimestre completo; depois, o satélite de IPCA é o da última edição. RMSE da curva sozinha em 1, 2 e 4 trimestres: "
                   f"{', '.join(br(so[h]['modelo'], 2) for h in pc.HORIZONTES)} p.p.", 1, "partes")
    s = q.iloc[-24:]
    g = fs.grafico("Serviços, rendimento e desocupação", [str(x) for x in s.index], [
        {"nome": "serviços em 4 trimestres", "valores": [round(float(v), 2) for v in s["serv4"]]},
        {"nome": "rendimento nominal em 4 trimestres", "valores": [None if not np.isfinite(v) else round(float(v), 2) for v in s["salario"]]},
        {"nome": "desocupação", "valores": [None if v != v else round(float(v), 2) for v in d["u"].reindex(s.index)], "estilo": "tracejado"},
    ], "%", "Rendimento habitual da PNAD Contínua vezes o IPCA; fora da equação, porque a série começa em 2012.", "salarios")
    sal = q["salario"].dropna()
    resumo = [f"Serviços em 4 trimestres a {br(float(q['serv4'].iloc[-1]))}%, com rendimento nominal a {br(float(sal.iloc[-1]))}% ({sal.index[-1]})",
              f"Desocupação de {br(float(d['u'].iloc[-1]))}% em {d['u'].index[-1]}, {br(abs(float(q['hiato_u'].dropna().iloc[-1])))} p.p. "
              f"{'abaixo' if q['hiato_u'].dropna().iloc[-1] < 0 else 'acima'} da média de 5 anos"]
    return pc.montar(ficha, "serv", q["serv"], d["grupos"], prev, av, ed, [t2, t1], [g], resumo,
                     fdados.informacao({**d["grupos"], **{k: d[k] for k in sm.SGS}, "focus12": d["exp"]}), d["fontes"], [],
                     {"phillips": [round(float(v), 3) for v in ph], "coeficientes": {k: round(v, 4) for k, v in coef.items()},
                      "avaliacao_phillips": so}, "Média da curva de Phillips e dos serviços do satélite de IPCA.",
                     "Modelo: a média das duas projeções.")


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
    d = sm.coleta()
    q = sm.trimestral(d)
    ref = pc.grupo_no_satelite_ipca(pc.base_ipca(), "serv", q.index[q.index >= pd.Period(pc.INICIO_OOS, freq="Q")])
    fs.gravar(PASTA_SAT, editar(d, ficha, ref, pc.edicao_ipca(d["grupos"])), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Satélite de petróleo do FPAS, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.petroleo.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs
from qpm import dados as qd

from . import petroleo_modelo as pm

PASTA_SAT = Path(__file__).resolve().parent
RAIZ = PASTA_SAT.parent.parent


def _br(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


def editar(st, data, fonte_steo, diario, fonte_brent, ficha, q0=None):
    """Monta a edição.

    Parameters
    ----------
    st : pandas.Series
        STEO mensal (`petroleo_modelo.steo`).
    data : str
        Data da edição do STEO.
    fonte_steo, fonte_brent : str
        Fontes efetivas.
    diario : pandas.Series
        Brent diário.
    ficha : dict
        Ficha do satélite.
    q0 : pandas.Period, optional
        Primeiro trimestre da projeção do QPM (padrão: o do último dia com
        Brent).

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ult = diario.index.max()
    qh = pd.Period(ult, freq="Q")
    q0 = q0 or qh
    traj = pm.trajetoria(st, diario, min(q0, qh))
    sig = pm.volatilidade(diario)
    cen = pm.cenarios(traj, sig, qh)
    lin = [[str(q), float(cen.loc[q, "baixo"]), float(cen.loc[q, "base"]), float(cen.loc[q, "alto"]),
            f"{traj.loc[q, 'dias_obs']} dias observados, {traj.loc[q, 'meses_steo']} meses do STEO"] for q in cen.index]
    tab = fs.tabela("Brent: premissa e cenários", ["Trimestre", "Baixo", "Base (STEO)", "Alto", "Composição"], lin,
                    f"US$/barril, média do trimestre. STEO de {data}. Faixa de 90% com σ = {_br(100 * sig)}% por trimestre.", 1, "brent")
    hist = diario.groupby(diario.index.to_period("Q")).mean()
    hist = hist[hist.index < qh].iloc[-12:]
    xs = [str(q) for q in hist.index] + [str(q) for q in cen.index]
    nh, nc = len(hist), len(cen)
    g = fs.grafico("Brent: histórico e premissa", xs, [
        {"nome": "observado", "valores": [round(float(v), 2) for v in hist] + [None] * nc},
        {"nome": "STEO", "valores": [None] * (nh - 1) + [round(float(hist.iloc[-1]), 2)] + [round(float(v), 2) for v in cen["base"]],
         "cor": "#c2571a", "inferior": [None] * nh + [round(float(v), 2) for v in cen["baixo"]],
         "superior": [None] * nh + [round(float(v), 2) for v in cen["alto"]]},
    ], "US$/barril", "Faixa de 90%.", chave="brent")
    sug = [fs.sugestao("L_POIL", str(q), float(cen.loc[q, "base"]), f"satélite de petróleo, STEO de {data}",
                       f"{traj.loc[q, 'dias_obs']} dias observados e {traj.loc[q, 'meses_steo']} meses do STEO",
                       (float(cen.loc[q, "baixo"]), float(cen.loc[q, "alto"]))) for q in cen.index if q >= q0]
    resumo = [f"Brent de {_br(float(diario.iloc[-1]), 2)} US$/barril em {ult:%d/%m/%Y}; média de {_br(float(cen['base'].iloc[0]))} no {cen.index[0]}",
              f"STEO de {data}: {_br(float(cen['base'].iloc[-1]))} US$/barril no {cen.index[-1]} "
              f"(faixa de 90% de {_br(float(cen['baixo'].iloc[-1]))} a {_br(float(cen['alto'].iloc[-1]))})"]
    avaliacao = fav.resumo(ficha["criterio"], "premissa", [], ["Fonte"], "—", "Premissa da EIA; cenários pela volatilidade histórica.")
    chave = {"steo": data, "brent": f"{ult:%Y-%m-%d}"}
    return fs.edicao(ficha, f"{ult:%Y-%m-%d}", "independente", chave, resumo, [tab], [g], avaliacao, sug,
                     fdados.informacao({"brent_diario": diario}), {"STEO": fonte_steo, "Brent diário": fonte_brent}, [],
                     {"steo": data, "trimestres": [str(q) for q in cen.index], **{k: [round(float(v), 3) for v in cen[k]] for k in cen},
                      "sigma": round(sig, 4)}, origem=f"Brent até {ult:%d/%m/%Y}")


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
    from qpm import chave_vintage
    ficha = fs.ler_ficha(PASTA_SAT)
    a = fs.argumentos(ficha["nome"], ficha).parse_args(argv)
    st, data, fst = pm.steo()
    diario, fbr = qd.brent_diario(com_fonte=True)
    vs = sorted((p for p in (RAIZ / "vintages").glob("*") if (p / "estado.json").exists()), key=lambda p: chave_vintage(p.name))
    q0 = None
    if vs:
        e = json.loads((vs[-1] / "estado.json").read_text())
        q0 = pd.Period(e["ultimo_trimestre"], freq="Q") + 1
    fs.gravar(PASTA_SAT, editar(st, data, fst, diario, fbr, ficha, q0), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

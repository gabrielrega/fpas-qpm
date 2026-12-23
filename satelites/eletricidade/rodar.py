"""Satélite de eletricidade e hidrologia do FPAS, no contrato comum dos
satélites (`fpas.satelite`).

Uso: ``python -m satelites.eletricidade.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import eletricidade_modelo as em

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1, sinal=False):
    t = f"{v:+.{d}f}" if sinal else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−")


def editar(D, ficha):
    """Monta a edição.

    Parameters
    ----------
    D : dict
        Saída de `eletricidade_modelo.coleta`.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    band, bonus = em.bandeiras(aneel=D.get("bandeiras"))
    d = em.painel(D["ear"], D["energia"], band, bonus)
    p = em.projetar(d)
    pos = em.posicao(D["ear"])
    av = em.avaliar(d)
    lin = [[m, v, v - 1.645 * p["dp"], v + 1.645 * p["dp"], D["peso"] / 100 * v,
            band["cor"].get(pd.Period(m, freq="M"), f"{band['cor'].iloc[-1]} (hipótese)")] for m, v in zip(p["meses"], p["var"])]
    tab = fs.tabela("Energia elétrica residencial no IPCA", ["Mês", "Variação (%)", "Faixa de 90%: de", "até", "Contribuição (p.p.)", "Bandeira"],
                    lin, f"Peso no IPCA de {_br(D['peso'], 2)}%. Cada R$ 1 por 100 kWh de bandeira: {_br(p['coef'], 2)} p.p. na conta. Sem bandeira publicada, a última fica parada.", 2, "projecao")
    tab_e = fs.tabela("Reservatórios do SIN", ["Data", "EAR (%)", "Média dos 10 anos (%)", "Mínimo (%)", "Máximo (%)", "Percentil"],
                      [[pos["data"], pos["ear"], pos["media"], pos["minimo"], pos["maximo"], pos["percentil"]]],
                      "Mesmo dia do ano nos dez anos anteriores.", 1, "ear")
    avaliacao = fav.resumo(ficha["criterio"], "passa" if av[0] is not None and av[0] < av[1] else "nao_passa",
                           [["Energia elétrica, 1 mês", *av]], ["Previsão", "RMSE modelo", "RMSE média do mês", "p (DM)", "Meses"], "p.p. ao mês",
                           "Com a bandeira do mês, que a Aneel publica antes; ICMS e contas de compensação explicam boa parte do erro.")
    e = D["ear"]
    ult = e.index.max()
    um = e.loc[ult - pd.DateOffset(years=1):]
    ant = [e.get(x - pd.DateOffset(years=1)) for x in um.index]
    g = fs.grafico("Energia armazenada no SIN", [f"{x:%d/%m/%y}" for x in um.index[::7]], [
        {"nome": "últimos 12 meses", "valores": [round(float(v), 1) for v in um.iloc[::7]]},
        {"nome": "um ano antes", "valores": [None if v is None else round(float(v), 1) for v in ant[::7]], "estilo": "tracejado", "cor": "#9aa0a3"},
    ], "% da capacidade", chave="ear")
    resumo = [f"Reservatórios do SIN em {_br(pos['ear'])}% em {pd.Timestamp(pos['data']):%d/%m/%Y}: média de {_br(pos['media'])}% no mesmo dia dos dez "
              f"anos anteriores (percentil {pos['percentil']:.0f})",
              "Energia elétrica no IPCA: " + "; ".join(f"{m} {_br(v, 1, True)}%" for m, v in zip(p["meses"], p["var"]))]
    chave = {"ear": pos["data"], "ipca": str(D["energia"].index.max()), "bandeira": str(band.index[-1])}
    avisos = [] if pd.Timestamp(pos["data"]).to_period("M") <= band.index[-1] else [
        f"Bandeira tarifária digitada só até {band.index[-1]}: atualize satelites/eletricidade/premissas.toml."]
    return fs.edicao(ficha, pos["data"], "independente", chave, resumo, [tab, tab_e], [g], avaliacao, [],
                     fdados.informacao({"ear": D["ear"], "energia": D["energia"].to_timestamp()}), {k: str(v) for k, v in D["fontes"].items()}, avisos,
                     {"projecao": p, "ear": pos, "avaliacao": av}, origem=f"EAR até {pd.Timestamp(pos['data']):%d/%m/%Y}")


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
    fs.gravar(PASTA_SAT, editar(em.coleta(), ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

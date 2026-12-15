"""Satélite de PIB do FPAS: nowcast do PIB do primeiro trimestre sem PIB
divulgado, por bridge equations (pipeline da skill nowcast-pib-trimestral), no
contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.pib.rodar [--saida DIR] [--forcar]``

Edição nova quando muda o conjunto de informação (trimestre-alvo ou meses
divulgados de IBC-Br, PIM e PMC), salvo com ``--forcar``. A edição traz o
nowcast por modelo, a avaliação pseudo-OOS e a sugestão de tune do PIB tri
anualizado (`satelites.pib.ponte`).
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from fpas import avaliacao as fav
from fpas import satelite as fs

from . import pib_modelo as pm
from . import ponte

PASTA_SAT = Path(__file__).resolve().parent


def _tri(rotulo: str) -> str:
    """'2026T4' -> '2026Q4' (rótulo dos trimestres do QPM)."""
    return rotulo.replace("T", "Q")


def editar(R, pasta_tmp):
    """Monta a edição do satélite a partir da saída da pipeline.

    Parameters
    ----------
    R : dict
        ``resultados.json`` da pipeline.
    pasta_tmp : pathlib.Path
        Pasta da execução, com o CSV longo do pseudo-OOS.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    import pandas as pd

    ficha = fs.ler_ficha(PASTA_SAT)
    pref = R["modelo_preferido"]
    m_ref = max(R["m_atual"], 1)
    met = R["metricas_oos"]
    dm = R["diebold_mariano_vs_AR1"]
    linhas = []
    for mod, v in R["nowcast"].items():
        d = (dm.get(f"{mod}|m={m_ref}") or {}).get("ex-COVID")
        linhas.append([mod + (" (preferido)" if mod == pref else ""), met[f"{mod}|m={m_ref}"]["ex-COVID"]["RMSE"],
                       met[f"{mod}|m=3"]["ex-COVID"]["RMSE"], None if not d else d["estat"], None if not d else d["p"]])
    passa = met[f"{pref}|m={m_ref}"]["ex-COVID"]["RMSE"] <= met[f"AR(1)|m={m_ref}"]["ex-COVID"]["RMSE"]
    avaliacao = fav.resumo(ficha["criterio"], "passa" if passa else "nao_passa", linhas,
                           ["Modelo", f"RMSE m = {m_ref}", "RMSE m = 3", "DM vs AR(1)", "p"], "p.p. de QoQ",
                           "Pseudo-OOS por meses de informação, ex-COVID. DM negativo: melhor que o AR(1).")
    tab_now = fs.tabela("Nowcast por modelo", ["Modelo", "QoQ (%)", "Banda de 90%", "RMSE"],
                        [[k + (" ★" if k == pref else ""), v["pib_qoq"], f"{v['ic90_lo']:.2f} a {v['ic90_hi']:.2f}".replace(".", ","), v["rmse_oos_exCOVID"]]
                         for k, v in R["nowcast"].items()], f"Trimestre-alvo {R['alvo']}; {R['m_atual']}/3 meses de informação.", 2, "nowcast")
    tab_ind = fs.tabela("Indicadores no trimestre-alvo", ["Indicador", "QoQ (%)", "Meses divulgados"],
                        [[k.upper(), v, R["meses_disp"][k]] for k, v in R["indicadores_alvo_qoq"].items()],
                        "Variação da média trimestral; meses que faltam completados por AR mensal.", 2, "indicadores")
    # Gráfico: pseudo-OOS do modelo preferido em m = m_ref e o nowcast
    oos = pd.read_csv(pasta_tmp / R["csv"])
    o = oos[(oos.tipo == "pseudo_oos") & (oos.modelo == pref) & (oos.meses_info == m_ref)].tail(20)
    x = list(o["trimestre"]) + [R["alvo"]]
    now = R["nowcast"][pref]
    g = fs.grafico(f"PIB QoQ: realizado e previsto ({pref}, m = {m_ref})", x, [
        {"nome": "realizado", "valores": [round(v, 2) for v in o["pib_qoq_obs"]] + [None]},
        {"nome": "previsto (pseudo-OOS)", "valores": [round(v, 2) for v in o["pib_qoq_pred"]] + [None], "estilo": "tracejado", "cor": "#2f6fa8"},
        {"nome": "nowcast", "valores": [None] * len(o) + [now["pib_qoq"]], "estilo": "pontos", "cor": "#c2571a",
         "inferior": [None] * len(o) + [now["ic90_lo"]], "superior": [None] * len(o) + [now["ic90_hi"]]},
    ], "% QoQ, dessazonalizado", chave="pseudo-oos")
    f = R.get("focus") or {}
    resumo = [f"PIB do {R['alvo']}: {now['pib_qoq']:+.2f}% contra o trimestre anterior ({pref}), banda de 90% de {now['ic90_lo']:.2f} a {now['ic90_hi']:.2f}".replace(".", ","),
              f"Equivale a {R['nowcast_yoy_sa']:.2f}% contra o mesmo trimestre do ano anterior (índice dessazonalizado)".replace(".", ",")
              + (f"; Focus a/a {f['mediana_yoy']:.2f}% (sem ajuste)".replace(".", ",") if f.get("mediana_yoy") is not None else ""),
              f"Informação: {R['m_atual']} de 3 meses do trimestre"]
    fontes = {f"SGS {k}": v for k, v in pm.FONTES.items()}
    chave = {"alvo": R["alvo"], "meses_disp": R["meses_disp"]}
    return fs.edicao(ficha, f"{R['alvo']}-m{R['m_atual']}", "independente", chave, resumo, [tab_now, tab_ind], [g],
                     avaliacao, ponte.sugestoes(R, _tri(R["alvo"])), {}, fontes, R.get("avisos", []),
                     {k: R[k] for k in ["alvo", "m_atual", "meses_disp", "ultimo_pib", "nowcast", "modelo_preferido",
                                        "nowcast_yoy_sa", "focus", "indicadores_alvo_qoq", "ragged_edge", "amostra",
                                        "teste_sazonalidade"] if k in R},
                     origem=f"{R['alvo']}, {R['m_atual']}/3 meses")


def main(argv=None):
    """Roda o nowcast do PIB e grava a edição.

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
    tmp = Path(tempfile.mkdtemp())
    sys.argv = ["pib_modelo", "--saida", str(tmp)]
    pm.main()
    R = json.loads((tmp / "resultados.json").read_text())
    fs.gravar(PASTA_SAT, editar(R, tmp), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Satélite de PIB do FPAS: nowcast do PIB do primeiro trimestre sem PIB
divulgado, por bridge equations (pipeline da skill nowcast-pib-trimestral) e modelo de fatores, no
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

import pandas as pd

from fpas import avaliacao as fav
from fpas import satelite as fs

from . import pib_modelo as pm
from . import fatores, ponte, variante

PASTA_SAT = Path(__file__).resolve().parent


def _tri(rotulo: str) -> str:
    """'2026T4' -> '2026Q4' (rótulo dos trimestres do QPM)."""
    return rotulo.replace("T", "Q")


def editar(R, pasta_tmp, imf=None):
    """Monta a edição do satélite a partir da saída da pipeline.

    Parameters
    ----------
    R : dict
        ``resultados.json`` da pipeline.
    pasta_tmp : pathlib.Path
        Pasta da execução, com o CSV longo do pseudo-OOS.
    imf : dict, optional
        Rodada do IMFNow (`variante.resultados`), para comparação.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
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
    oos_csv = pd.read_csv(pasta_tmp / R["csv"])
    av_imf = variante.avaliar_imfnow(imf, oos_csv) if imf else {}
    if m_ref in av_imf:
        a, a3 = av_imf[m_ref], av_imf.get(3, {})
        linhas.append([f"IMFNow ({imf['melhor']})", a["RMSE"], a3.get("RMSE"), a["dm"]["estat"], a["dm"]["p"]])
    passa = met[f"{pref}|m={m_ref}"]["ex-COVID"]["RMSE"] <= met[f"AR(1)|m={m_ref}"]["ex-COVID"]["RMSE"]
    avaliacao = fav.resumo(ficha["criterio"], "passa" if passa else "nao_passa", linhas,
                           ["Modelo", f"RMSE m = {m_ref}", "RMSE m = 3", "DM vs AR(1)", "p"], "p.p. de QoQ",
                           "Pseudo-OOS por meses de informação, ex-COVID. DM negativo: melhor que o AR(1)."
                           + (f" Fatores contra as bridges, p com m = {m_ref}: "
                              + "; ".join(f"{k} {v:.2f}".replace(".", ",") for k, v in R["fatores_vs_bridges"][str(m_ref)].items()) + "."
                              if "fatores_vs_bridges" in R else "")
                           + (f" IMFNow nos {av_imf[m_ref]['n']} trimestres em comum, com hiperparâmetros calibrados na amostra completa "
                              "(favorece o IMFNow)." if m_ref in av_imf else ""))
    linhas_now = [[k + (" ★" if k == pref else ""), v["pib_qoq"], f"{v['ic90_lo']:.2f} a {v['ic90_hi']:.2f}".replace(".", ","), v["rmse_oos_exCOVID"]]
                  for k, v in R["nowcast"].items()]
    n_imf = variante.nowcast_imfnow(imf, R["alvo"]) if imf else None
    if n_imf:
        linhas_now.append([f"IMFNow ({imf['melhor']})", n_imf["pib_qoq"], f"{n_imf['ic90_lo']:.2f} a {n_imf['ic90_hi']:.2f}".replace(".", ","),
                           av_imf.get(m_ref, {}).get("RMSE")])
    tab_now = fs.tabela("Nowcast por modelo", ["Modelo", "QoQ (%)", "Banda de 90%", "RMSE"], linhas_now,
                        f"Trimestre-alvo {R['alvo']}; {R['m_atual']}/3 meses de informação."
                        + ("" if n_imf or not imf else f" A rodada do IMFNow ({imf['pasta']}) não tem o trimestre-alvo."), 2, "nowcast")
    t1 = variante.t_mais_1(oos_csv, pref, m_ref, R["nowcast"][pref]["pib_qoq"], R["alvo"])
    tab_t1 = fs.tabela("Trimestre seguinte (t+1)", ["Trimestre", "QoQ (%)", "Banda de 90%", "RMSE", "RMSE do AR(1) em 2 passos"],
                       [[t1["trimestre"], t1["pib_qoq"], f"{t1['ic90_lo']:.2f} a {t1['ic90_hi']:.2f}".replace(".", ","), t1["rmse"], t1["rmse_ar2"]]],
                       f"AR(1) do PIB alimentado pelo nowcast ({pref}); pseudo-OOS desde 2012, ex-COVID, {t1['n']} trimestres."
                       + (" Ainda não bate o AR(1) em dois passos: use com cautela." if t1["rmse_ar2"] is not None and t1["rmse"] >= t1["rmse_ar2"] else ""), 2, "t1")
    tab_ind = fs.tabela("Indicadores no trimestre-alvo", ["Indicador", "QoQ (%)", "Meses divulgados"],
                        [[k.upper(), v, R["meses_disp"][k]] for k, v in R["indicadores_alvo_qoq"].items()],
                        "Variação da média trimestral; meses que faltam completados por AR mensal.", 2, "indicadores")
    # Gráfico: pseudo-OOS do modelo preferido em m = m_ref e o nowcast
    oos = oos_csv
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
              f"Informação: {R['m_atual']} de 3 meses do trimestre",
              f"Trimestre seguinte ({t1['trimestre']}): {t1['pib_qoq']:+.2f}% (AR(1) a partir do nowcast)".replace(".", ",")]
    if n_imf:
        resumo.append(f"IMFNow: {n_imf['pib_qoq']:+.2f}% no {R['alvo']}".replace(".", ","))
    fontes = {f"SGS {k}": v for k, v in pm.FONTES.items()}
    if imf:
        fontes["IMFNow"] = imf["fonte"]
    chave = {"alvo": R["alvo"], "meses_disp": R["meses_disp"]}
    sug = ponte.sugestoes(R, _tri(R["alvo"])) + ponte.sugestao_t1(t1, pref)
    return fs.edicao(ficha, f"{R['alvo']}-m{R['m_atual']}", "independente", chave, resumo, [tab_now, tab_t1, tab_ind], [g],
                     avaliacao, sug, {}, fontes, R.get("avisos", []),
                     {k: R[k] for k in ["alvo", "m_atual", "meses_disp", "ultimo_pib", "nowcast", "modelo_preferido",
                                        "nowcast_yoy_sa", "focus", "indicadores_alvo_qoq", "ragged_edge", "amostra",
                                        "teste_sazonalidade"] if k in R} | {"t_mais_1": t1, "imfnow": {"nowcast": n_imf, "avaliacao": av_imf,
                                                                                         "rodada": imf["pasta"] if imf else None}},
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
    R, oos = fatores.incluir(R, pd.read_csv(tmp / R["csv"]), {k: pm.sgs(c) for k, c in pm.CODIGOS_MENSAIS.items()}, pm.sgs(pm.CODIGO_PIB))
    oos.to_csv(tmp / R["csv"], index=False)
    fs.gravar(PASTA_SAT, editar(R, tmp, variante.resultados()), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Satélite de combustíveis no Brasil do FPAS, no contrato comum dos satélites
(`fpas.satelite`).

Uso: ``python -m satelites.combustiveis.rodar [--saida DIR] [--forcar]``
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import combustiveis_modelo as cm

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1, sinal=True):
    t = f"{v:+.{d}f}" if sinal else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−")


def editar(D, ficha):
    """Estima, avalia, projeta e monta a edição.

    Parameters
    ----------
    D : dict
        Saída de `combustiveis_modelo.coleta`.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ult = D["var"].dropna(how="all").index.max()
    fim = pd.Period(f"{ult.year + 1}-12", freq="M")
    oil, obs = cm.petroleo_reais(D["brent"], D["ptax"], D["steo"], fim)
    p = cm.projetar(D["var"], D["peso"], oil, fim)
    anp, curso, tabs, resumo_anp = D.get("anp"), {}, [], []
    if anp:
        for k in cm.PRODUTOR:
            c = cm.mes_em_curso(cm.painel_produtor(D["var"][k], anp["produtor"][k]))
            if c:       # o preço de produtor da ANP chega antes do IPCA e prevê melhor o mês
                curso[k] = c
                p[k]["var"][0] = c[1]
                p[k]["contrib"][0] = p[k]["peso"] / 100 * c[1]
        lin_c = [cm.avaliar_produtor(D["var"][k], anp["produtor"][k], oil[obs], D["var"], k) for k in cm.PRODUTOR]
        tabs.append(fs.tabela("Mês em curso pelo preço de produtor da ANP", ["Item", "Mês", "Variação no IPCA (%)", "Semanas da ANP",
                              "RMSE com a ANP", "RMSE com o Brent", "p (DM)", "Meses avaliados"],
                              [[l[0], str(curso[k][0]) if k in curso else "–", curso[k][1] if k in curso else None,
                                str(curso[k][2]) if k in curso else "–", l[1], l[2], l[3], str(l[4])] for k, l in zip(cm.PRODUTOR, lin_c)],
                              "Substitui a projeção pelo Brent no primeiro mês. RMSE em p.p. ao mês, fora da amostra, com o mês completo.", 2, "mes_em_curso"))
        lin_d, xs, ser = [], None, []
        for k in cm.PRODUTOR:
            d = cm.defasagem(anp["produtor"][k], anp["paridade"][k], cm.liquido(k, anp["produtor"][k].index))
            u = d.iloc[-1]
            lin_d.append([cm.ROTULOS[k], f"{d.index[-1].start_time:%d/%m/%Y}", *[float(u[c]) for c in ("produtor", "recebido", "paridade", "rs", "pct")],
                          float(d["pct"].iloc[-4:].mean()), float(d["pct"].iloc[-52:].mean())])
            resumo_anp.append(f"{cm.ROTULOS[k]}: produtor recebe {_br(abs(float(u['pct'])), 0, False)}% "
                              f"{'menos' if u['pct'] < 0 else 'mais'} que a paridade de importação, descontados os tributos e somada a subvenção (semana de {d.index[-1].start_time:%d/%m})")
            xs = [f"{w.start_time:%d/%m/%y}" for w in d.index]
            ser.append({"nome": cm.ROTULOS[k], "valores": [round(float(v), 1) for v in d["pct"]]})
        tabs.append(fs.tabela("Defasagem contra a paridade de importação", ["Produto", "Semana de", "Preço de produtor (R$/l)", "Recebido (R$/l)",
                              "Paridade (R$/l)", "Defasagem (R$/l)", "Defasagem (%)", "Média de 4 semanas (%)", "Média de 52 semanas (%)"], lin_d,
                              "Recebido: preço de produtor sem PIS/Cofins e Cide e com a subvenção federal (premissas.toml, valores aproximados). "
                              "Paridade: média de cinco portos, sem tributos (S&P Global, publicada pela ANP). Negativo: abaixo da paridade.", 2, "defasagem"))
        n = min(len(s["valores"]) for s in ser)
        for s in ser:
            s["valores"] = s["valores"][-n:]
        graf_d = fs.grafico("Defasagem contra a paridade de importação", xs[-n:], ser, "%", "Negativo: o produtor recebe menos que a paridade. De abril a agosto de 2026, o preço do diesel na ANP alterna semanas que parecem com e sem o desconto da subvenção: a defasagem do diesel nesse período não é confiável.", "defasagem")
    anos = [ult.year, ult.year + 1]
    lin_a = []
    for k in cm.ITENS:
        lin_a.append([cm.ROTULOS[k], p[k]["peso"], p[k]["repasse"]] + [cm.acumulado(D["var"], p, k, a) for a in anos])
    tab_a = fs.tabela("Combustíveis no IPCA: ano", ["Item", "Peso no IPCA (%)", "Repasse em 4 meses"] + [f"{a} (%)" for a in anos], lin_a,
                      f"Dezembro sobre dezembro, com o realizado até {ult} e a projeção depois. Repasse: p.p. do item por 1% de Brent em "
                      f"reais, somado no mês e nos três anteriores, desde mai/2023. Brent pelo STEO de {D['steo_data']}; câmbio parado.", 2, "anual")
    lin_m = [[m, oil.get(pd.Period(m, freq="M"))] + [p[k]["var"][i] for k in cm.ITENS] + [sum(p[k]["contrib"][i] for k in cm.ITENS)]
             for i, m in enumerate(p["meses"])]
    tab_m = fs.tabela("Projeção mensal", ["Mês", "Brent em reais (%)"] + [f"{cm.ROTULOS[k]} (%)" for k in cm.ITENS] + ["Contribuição ao IPCA (p.p.)"],
                      lin_m, "Variação no mês.", 2, "mensal")
    av = cm.avaliar(D["var"], oil[obs])
    ok = all(l[1] < l[2] for l in av if l[0] in (cm.ROTULOS["gasolina"], cm.ROTULOS["diesel"]))
    avaliacao = fav.resumo(ficha["criterio"], "passa" if ok else "nao_passa", av, ["Item", "RMSE modelo", "RMSE média", "p (DM)", "Meses"],
                           "p.p. ao mês", "Previsão de 1 mês com o Brent em reais conhecido (avaliação do repasse, não do Brent).")
    s = D["var"].copy()
    g = fs.grafico("Combustíveis no IPCA em 12 meses", [str(m) for m in s.index[-36:]], [
        {"nome": cm.ROTULOS[k], "valores": [round(float(v), 2) if v == v else None for v in
                                             ((1 + s[k] / 100).rolling(12).apply(lambda x: x.prod()) - 1).mul(100).iloc[-36:]]}
        for k in cm.ITENS], "%", chave="doze_meses")
    c_ano = {a: sum(p[k]["contrib"][i] for k in cm.ITENS for i, m in enumerate(p["meses"]) if m.startswith(str(a))) for a in anos}
    resumo = [f"{cm.ROTULOS[k]}: {_br(lin_a[i][4]) if lin_a[i][4] is not None else '–'}% em {anos[1]}" for i, k in enumerate(cm.ITENS)]
    resumo.append(f"Contribuição dos meses projetados ao IPCA: {_br(c_ano[anos[0]], 2)} p.p. em {anos[0]} e {_br(c_ano[anos[1]], 2)} p.p. em {anos[1]}")
    chave = {"ipca": str(ult), "steo": D["steo_data"], "brent": f"{D['brent'].index.max():%Y-%m}",
             "anp": f"{anp['produtor']['gasolina'].index.max():%Y-%m-%d}" if anp else None}
    return fs.edicao(ficha, str(ult), "independente", chave, resumo + resumo_anp, [tab_a, *tabs, tab_m], [g] + ([graf_d] if anp else []), avaliacao, [],
                     fdados.informacao({k: D["var"][k].dropna().to_timestamp() for k in cm.ITENS} | {"brent": D["brent"]}),
                     {k: str(v) for k, v in {**D["fontes"], **(anp["fontes"] if anp else {})}.items()}, [],
                     {"meses": p["meses"], **{k: {kk: (vv if not isinstance(vv, list) else [round(x, 4) for x in vv]) for kk, vv in p[k].items()}
                                              for k in cm.ITENS},
                      "anual": {k: {str(a): lin_a[i][3 + j] for j, a in enumerate(anos)} for i, k in enumerate(cm.ITENS)},
                      "avaliacao": av}, origem=f"IPCA até {ult}")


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
    fs.gravar(PASTA_SAT, editar({**cm.coleta(), "anp": cm.coleta_anp()}, ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

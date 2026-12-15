"""Satélite de IPCA do FPAS: projeção mensal bottom-up (alimentação no
domicílio, industriais, serviços e administrados) no contrato comum dos
satélites (`fpas.satelite`).

Uso: ``python -m satelites.ipca.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--cache DIR] [--forcar]``

- Independente: só dados públicos; câmbio constante nos meses projetados.
- Condicionado: câmbio dos meses projetados pela projeção da casa vigente.

Edição nova quando sai um IPCA novo (ou muda a casa, no modo condicionado),
salvo com ``--forcar``. A edição traz a projeção mensal e anual, a avaliação
pseudo-OOS e as sugestões de tune trimestrais para o QPM (`satelites.ipca.ponte`).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs
from qpm import dados
from qpm import modelo as M

from . import ipca_modelo as im
from . import ponte

PASTA_SAT = Path(__file__).resolve().parent
CACHE_SA = Path(__file__).resolve().parents[2] / "dados" / "cache" / "ipca_sa.csv"
N_TRIMESTRES = 2  # trimestres à frente com algum mês projetado


def _anual(x):
    """Variações mensais (%) -> trimestre anualizado (%)."""
    return float((np.prod(1 + np.asarray(x) / 100) ** 4 - 1) * 100)


def _log(v):
    return 100 * np.log1p(v / 100)


def fatores_ipca(ipca: pd.Series):
    """Fatores sazonais do IPCA cheio.

    Usa os fatores implícitos no dessazonalizado do IBGE (bruto − dessazonalizado,
    média dos últimos 5 anos), como no QPM. Sem a série do IBGE em cache, usa os
    do pipeline (`qpm.dados.fatores_sazonais`).

    Parameters
    ----------
    ipca : pandas.Series
        IPCA, variação mensal, %, sem ajuste.

    Returns
    -------
    fatores : pandas.Series
        Fator por mês do ano (1 a 12), p.p. da variação mensal.
    sa : pandas.Series or None
        IPCA dessazonalizado do IBGE, variação mensal, %, quando disponível.
    descricao : str
        Origem dos fatores, para o registro da saída.
    """
    if CACHE_SA.exists():
        sa = pd.read_csv(CACHE_SA, parse_dates=["data"]).set_index("data")["valor"]
        dif = (ipca - sa).dropna()
        dif = dif[dif.index >= dif.index.max() - pd.DateOffset(years=5)]
        return dif.groupby(dif.index.month).mean(), sa, "fatores implícitos do IBGE (SIDRA 118)"
    return dados.fatores_sazonais(ipca), None, "fatores do pipeline (SIDRA indisponível)"


def trimestralizar(df: pd.DataFrame, mensal: pd.DataFrame):
    """Passa a projeção mensal para os trimestres do QPM.

    Junta observado e projetado, dessazonaliza e anualiza cada trimestre nas
    mesmas definições das séries que o QPM observa. O não-núcleo sai por
    diferença: ``DLA_CPIN = (DLA_CPI − w_x·DLA_CPIX) / (1 − w_x)``, em taxa
    contínua.

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal do satélite (variações mensais em %, sem ajuste), até a
        origem.
    mensal : pandas.DataFrame
        Projeção mensal por grupo e do IPCA, %.

    Returns
    -------
    linhas : list of dict
        Um trimestre por linha, desde o último totalmente observado até
        `N_TRIMESTRES` trimestres com algum mês projetado: ``DLA_CPI``,
        ``DLA_CPIX`` e ``DLA_CPIN`` (tri anualizado, dessazonalizado, % a.a.),
        meses e quantos foram projetados.
    descricao : str
        Origem dos fatores sazonais do IPCA cheio.
    """
    origem = df.index[-1]

    def serie(c):
        h = df[c].dropna()
        p = mensal[c]
        return pd.concat([h, p[~p.index.isin(h.index)]]).sort_index()

    grupos = {g: serie(g) for g in ["alim", "ind", "serv", "adm"]}
    ipca = serie("ipca")

    # Núcleo: mesmos pesos e mesmos fatores sazonais da série que o QPM observa
    nuc_hist = dados.composto({g: df[g] for g in M.NUCLEO}, M.NUCLEO)
    fx = dados.fatores_sazonais(nuc_hist)
    nuc = dados.composto(grupos, M.NUCLEO)
    nuc_sa = nuc - nuc.index.month.map(fx).values

    fi, sa_ibge, desc_sa = fatores_ipca(df["ipca"])
    ipca_sa = ipca - ipca.index.month.map(fi).values
    if sa_ibge is not None:  # meses já divulgados: dessazonalizado oficial
        comum = ipca_sa.index.intersection(sa_ibge.index)
        ipca_sa.loc[comum] = sa_ibge.loc[comum]

    w = M.PARAMETROS["w_x"]
    q0 = origem.to_period("Q")
    linhas = []
    q = q0 - 1
    while len([l for l in linhas if l["meses_projetados"] > 0]) < N_TRIMESTRES:
        meses = pd.period_range(q.start_time, q.end_time, freq="M").to_timestamp()
        if not all(m in ipca_sa.index and m in nuc_sa.index for m in meses):
            break
        cpi = _anual(ipca_sa.loc[meses])
        cpix = _anual(nuc_sa.loc[meses])
        cpin_log = (_log(cpi) - w * _log(cpix)) / (1 - w)
        proj = [m > origem for m in meses]
        linhas.append({
            "trimestre": str(q),
            "DLA_CPI": round(cpi, 3),
            "DLA_CPIX": round(cpix, 3),
            "DLA_CPIN": round(float(np.expm1(cpin_log / 100) * 100), 3),
            "meses": ", ".join(f"{m:%m/%y} {'proj' if p else 'obs'}" for m, p in zip(meses, proj)),
            "meses_projetados": int(sum(proj)),
        })
        q += 1
    return linhas, desc_sa


def ptax_da_casa(casa, ptax_hist, origem):
    """Trajetória mensal do câmbio a partir da projeção da casa.

    A média trimestral do R$/US$ da casa vale para o mês do meio de cada
    trimestre; os demais meses saem da interpolação em log, partindo da
    última PTAX mensal observada.

    Parameters
    ----------
    casa : dict
        Resultado congelado (``projecao["S"]`` em R$/US$, trimestral).
    ptax_hist : pandas.Series
        PTAX média mensal observada, R$/US$.
    origem : pandas.Timestamp
        Último mês com IPCA divulgado.

    Returns
    -------
    pandas.Series
        100·Δlog mensal da PTAX nos meses depois de `origem` (p.p. por mês).
    """
    pontos = {ptax_hist.dropna().index[-1]: float(ptax_hist.dropna().iloc[-1])}
    for q, v in zip(casa["trimestres_proj"], casa["projecao"]["S"]):
        if v is None:
            continue
        meio = pd.Period(q, freq="Q").start_time + pd.DateOffset(months=1)
        if meio > max(pontos):
            pontos[meio] = float(v)
    idx = pd.date_range(min(pontos), max(pontos), freq="MS")
    lv = pd.Series(np.log(list(pontos.values())), index=list(pontos.keys())).reindex(idx).interpolate()
    d = (100 * lv.diff()).dropna()
    return d[d.index > origem]


def editar(R, df, mensal, modo, casa_nome=None):
    """Monta a edição do satélite a partir da saída da pipeline.

    Parameters
    ----------
    R : dict
        ``resultados.json`` da pipeline (`satelites.ipca.ipca_modelo.main`).
    df : pandas.DataFrame
        Base mensal usada (variações em %).
    mensal : pandas.DataFrame
        Projeção mensal por grupo e do IPCA, %.
    modo : str
        Modo da edição.
    casa_nome : str, optional
        Resultado congelado usado no modo condicionado.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    tri, desc_sa = trimestralizar(df, mensal)
    rm = R["rmse_mensal"]
    aval = {h: {m: rm[h][m]["ex_covid"] for m in ["bottom_up", "direto", "sazonal", "focus"]}
            for h in ["1", "3", "6", "12"] if h in rm}
    passa = all(aval[h]["bottom_up"] < aval[h]["sazonal"] for h in ["1", "3"] if h in aval)
    avaliacao = fav.resumo(
        ficha["criterio"], "passa" if passa else "nao_passa",
        [[f"{h} {'mês' if h == '1' else 'meses'}", v["bottom_up"], v["direto"], v["sazonal"], v["focus"]] for h, v in aval.items()],
        ["Horizonte", "Bottom-up", "Direto", "Sazonal ingênuo", "Focus"], "RMSE mensal, p.p.",
        "Pseudo-OOS desde dez/2012, sem 2020–21. O Focus tem cerca de 15 dias a mais de informação.")
    rmse_bu = {h: v["bottom_up"] for h, v in aval.items()}

    meses = list(R["mensal"].items())
    tab_mensal = fs.tabela(
        "Projeção mensal", ["Mês", "IPCA", "Livres", "Alim. domicílio", "Industriais", "Serviços", "Administrados", "Focus"],
        [[k, v.get("ipca"), v.get("livres"), v.get("alim"), v.get("ind"), v.get("serv"), v.get("adm"), v.get("focus")]
         for k, v in meses], "Variação mensal, %, sem ajuste sazonal. Focus: mediana do último boletim.", 2, "mensal")
    tab_anual = fs.tabela(
        "Projeção anual", ["Ano", "IPCA", "Faixa de 80%", "Focus", "Livres", "Administrados"],
        [[a, v["ipca"], f"{v['b80'][0]:.1f} a {v['b80'][1]:.1f}".replace(".", ","), v["focus"]["ipca"], v["livres"], v["adm"]]
         for a, v in R["anual"].items()], "% no ano, dezembro sobre dezembro.", 1, "anual")
    tab_tri = fs.tabela(
        "Trimestres para o QPM", ["Trimestre", "IPCA", "Núcleo", "Alim. + adm.", "Meses"],
        [[t["trimestre"].replace("Q", "T"), t["DLA_CPI"], t["DLA_CPIX"], t["DLA_CPIN"], t["meses"]] for t in tri],
        "Tri anualizado e dessazonalizado, %. Núcleo = industriais + serviços; alim. + adm. por diferença.", 1, "trimestres")

    # Gráfico: IPCA mensal observado (24 meses) e projetado, com Focus
    obs = df["ipca"].dropna().iloc[-24:]
    x = [f"{d:%m/%y}" for d in obs.index] + [f"{pd.Timestamp(k + '-01'):%m/%y}" for k, _ in meses]
    n_obs = len(obs)
    g1 = fs.grafico("IPCA mensal", x, [
        {"nome": "observado", "valores": [round(float(v), 3) for v in obs] + [None] * len(meses)},
        {"nome": "projeção", "valores": [None] * (n_obs - 1) + [round(float(obs.iloc[-1]), 3)] + [v.get("ipca") for _, v in meses], "cor": "#c2571a"},
        {"nome": "Focus", "valores": [None] * n_obs + [v.get("focus") for _, v in meses], "estilo": "tracejado", "cor": "#9aa0a3"},
    ], "% no mês", chave="ipca-mensal")
    # IPCA 12 meses: observado e projetado
    serie = pd.concat([df["ipca"].dropna(), pd.Series({pd.Timestamp(k + "-01"): v.get("ipca") for k, v in meses}, dtype=float)])
    a12 = (100 * ((1 + serie / 100).rolling(12).apply(np.prod, raw=True) - 1)).iloc[-(24 + len(meses)):]
    g2 = fs.grafico("IPCA 12 meses", x, [
        {"nome": "observado", "valores": [round(float(v), 2) for v in a12.iloc[:n_obs]] + [None] * len(meses)},
        {"nome": "projeção", "valores": [None] * (n_obs - 1) + [round(float(v), 2) for v in a12.iloc[n_obs - 1:]], "cor": "#c2571a"},
    ], "%", chave="ipca-12m")

    anos = list(R["anual"].items())
    resumo = [f"IPCA de {v['ipca']:.1f}% em {a} (Focus: {v['focus']['ipca']:.1f}%)".replace(".", ",") for a, v in anos]
    m0k, m0 = meses[0]
    resumo.append(f"Próximo mês ({m0k}): {m0['ipca']:.2f}%".replace(".", ",") + (f"; Focus {m0['focus']:.2f}%".replace(".", ",") if m0.get("focus") is not None else ""))
    if modo == "condicionado":
        resumo.append(f"Condicionado ao câmbio da projeção da casa ({casa_nome}).")
    informacao = fdados.informacao({c: df[c] for c in ["ipca", "alim", "ind", "serv", "adm", "ptax", "icbr", "exp12"] if c in df})
    fontes = {f"SGS {k}": v for k, v in im.FONTES.items()}
    fontes["Focus"] = f"BCB Olinda, boletim de {R['focus_data']}"
    fontes["dessazonalização"] = desc_sa
    chave = {"origem": R["origem"], "casa": casa_nome}
    return fs.edicao(
        ficha, R["origem"], modo, chave, resumo, [tab_anual, tab_mensal, tab_tri], [g1, g2], avaliacao,
        ponte.sugestoes(tri, R["origem"], rmse_bu, modo), informacao, fontes, [],
        {"mensal": R["mensal"], "anual": R["anual"], "trimestres": tri, "pesos": R["pesos_T1"],
         "eventos": R["eventos"], "checagem": R["checagem"], "focus_data": R["focus_data"],
         "delta_ancora_pp_mes": R["delta_ancora_pp_mes"], "rmse_mensal_ex_covid": aval},
        casa=casa_nome, origem=f"IPCA até {R['origem']}; Focus de {R['focus_data']}")


def main(argv=None):
    """Roda o satélite de IPCA e grava a edição.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando (`fpas.satelite.argumentos` mais ``--cache``).

    Returns
    -------
    int
        Código de saída.
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    ap = fs.argumentos(ficha["nome"], ficha)
    ap.add_argument("--cache", default="")
    a = ap.parse_args(argv)
    if not a.cache:  # a coleta do modo condicionado e a pipeline usam os mesmos dados
        a.cache = tempfile.mkdtemp()

    casa_nome = None
    im.PTAX_FUTURO = None
    if a.modo == "condicionado":
        casa, casa_nome = fs.casa_vigente(a.casa)
        bruto = im.coleta(a.cache)
        origem = im.tratamento(bruto["df"])["ipca"].dropna().index[-1]
        im.PTAX_FUTURO = ptax_da_casa(casa, bruto["df"]["ptax"], origem)

    tmp = Path(tempfile.mkdtemp())
    sys.argv = ["ipca_modelo", "--saida", str(tmp)] + (["--cache", a.cache] if a.cache else [])
    im.main()
    R = json.loads((tmp / "resultados.json").read_text())
    df = pd.read_pickle(tmp / "base.pkl")
    mensal = pd.DataFrame(R["mensal"]).T
    mensal.index = pd.to_datetime(mensal.index + "-01")
    mensal = mensal.astype(float)
    ed = editar(R, df, mensal, a.modo, casa_nome)
    fs.gravar(PASTA_SAT, ed, a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

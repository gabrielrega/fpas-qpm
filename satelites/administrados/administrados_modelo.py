"""Modelo do satélite de administrados: soma dos itens com reajuste conhecido.

Mensal, um item do IPCA por vez, com o que se sabe na data:

- energia elétrica: média do mês do ano, bandeira tarifária da Aneel e
  devolução do bônus de Itaipu (`satelites.eletricidade`);
- gasolina e diesel: preço semanal de produtor da ANP
  (`satelites.combustiveis`); depois do primeiro mês, `INFLACAO_MES`;
- plano de saúde: a última variação mensal, porque o IBGE dilui o reajuste da
  ANS em parcelas mensais;
- produtos farmacêuticos: média do mesmo mês em 3 anos (reajuste da CMED em abril);
- gás de botijão, água e esgoto, ônibus, emplacamento e o resto do grupo: média
  do mesmo mês em 5 anos.

O grupo é a média ponderada pelos pesos do último IPCA (ADR 0067).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as D
from satelites import precos_comum as pc
from satelites.combustiveis import combustiveis_modelo as cm
from satelites.eletricidade import eletricidade_modelo as em

ITENS = {"gasolina": 7657, "diesel": 7659, "glp": 7482, "energia": 7485, "plano": 7696, "farmaceuticos": 7662, "agua": 7451,
         "onibus": 7628, "intermunicipal": 7631, "emplacamento": 7642}
"""Itens do IPCA (classificação 315 das tabelas 2938, 1419 e 7060)."""

ROTULOS = {"gasolina": "Gasolina", "diesel": "Óleo diesel", "glp": "Gás de botijão", "energia": "Energia elétrica", "plano": "Plano de saúde",
           "farmaceuticos": "Produtos farmacêuticos", "agua": "Água e esgoto", "onibus": "Ônibus urbano", "intermunicipal": "Ônibus intermunicipal",
           "emplacamento": "Emplacamento e licença", "demais": "Demais administrados"}
"""Nomes dos itens."""

PESO_GRUPO = 26.0
"""Peso dos administrados no IPCA usado para isolar os demais itens, %."""

INFLACAO_MES = 0.30
"""Variação mensal da gasolina e do diesel depois do primeiro mês, %."""

INICIO_OOS = "2014Q4"
"""Primeira origem: os itens começam em 2006 e as médias pedem alguns anos."""

ANS = {2010: 6.73, 2011: 7.69, 2012: 7.93, 2013: 9.04, 2014: 9.65, 2015: 13.55, 2016: 13.57, 2017: 13.55, 2018: 10.00, 2019: 7.35,
       2020: 8.14, 2021: -8.19, 2022: 15.50, 2023: 9.63, 2024: 6.91, 2025: 6.06, 2026: 5.11}
"""Teto da ANS para os planos individuais, % (maio do ano a abril do seguinte); contexto."""


def coleta():
    """Itens e grupos do IPCA, bandeiras, EAR e preço de produtor, com cópia local.

    Returns
    -------
    dict
        ``grupos`` (variação mensal, %), ``var`` e ``peso`` (itens, mensais),
        ``energia`` (painel de `satelites.eletricidade`), ``produtor`` (R$/litro,
        semanal) e ``fontes``.
    """
    g, f = {}, {}
    for k, c in pc.GRUPOS.items():
        g[k], f[f"IPCA {pc.ROTULOS[k].lower()}"] = D.serie_sgs(c, "01/01/2004")
    tab = {}
    cod = {c: k for k, c in ITENS.items()}
    for v, nome in ((63, "var"), (66, "peso")):
        fr = []
        for t in (2938, 1419, 7060):
            x, f[f"IPCA {t} v{v}"] = D.tabela_sidra(f"ipca_administrados_{t}_{v}", t, v, 315, list(ITENS.values()))
            fr.append(x)
        x = pd.concat(fr)
        p = x.assign(item=x["categoria"].astype(int).map(cod)).pivot_table(index="periodo", columns="item", values="valor")
        p.index = pd.PeriodIndex([f"{str(s)[:4]}-{str(s)[4:6]}" for s in p.index], freq="M")
        tab[nome] = p.sort_index()
    ear, f["EAR"] = D.com_copia("ons_ear_sin", lambda: em._ear(range(2002, pd.Timestamp.today().year + 1)), "ONS, EAR diária por subsistema")
    ear.index = pd.DatetimeIndex(ear.index)
    aneel, f["Bandeiras"] = em.bandeiras_aneel()
    anp = cm.coleta_anp()
    f.update({k: v for k, v in anp["fontes"].items() if "produtor" in k})
    return {"grupos": g, **tab, "energia": em.painel(ear, tab["var"]["energia"], *em.bandeiras(aneel=aneel)), "produtor": anp["produtor"], "fontes": f}


def itens_completos(d):
    """Itens com os demais administrados, isolados do grupo oficial.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.

    Returns
    -------
    var, peso : pandas.DataFrame
        Mensais, % e % do IPCA; ``demais`` é o que falta para o grupo.
    """
    a = d["grupos"]["adm"].copy()
    a.index = a.index.to_period("M")
    v, w = d["var"].copy(), d["peso"].reindex(d["var"].index).ffill()
    a = a.reindex(v.index)
    resto = PESO_GRUPO - w.sum(axis=1)
    v["demais"] = (a * PESO_GRUPO - (v * w).sum(axis=1)) / resto
    return v, w.assign(demais=resto)


def _sazonal(s, o, t, anos):
    x = s.loc[:o].dropna()
    return float(x[x.index.month == t.month].iloc[-anos:].mean())


def projetar_itens(d, v, o, meses=12, em_curso=False):
    """Projeção mensal de cada item a partir de uma origem.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.
    v : pandas.DataFrame
        Itens (`itens_completos`).
    o : pandas.Period
        Último mês de IPCA conhecido.
    meses : int
        Meses projetados.
    em_curso : bool
        Usar os preços de produtor já publicados depois de `o`; ``False`` na
        avaliação, que para na origem.

    Returns
    -------
    pandas.DataFrame
        Variação, %, uma coluna por item.
    """
    E = d["energia"]
    ene = E.copy()
    ene.loc[ene.index > o, "y"] = np.nan
    r = em._ajustar(ene, o + 1)
    comb = {}
    for k in cm.PRODUTOR:
        c = cm.mes_em_curso(cm.painel_produtor(d["var"][k].loc[:o], d["produtor"][k])) if em_curso else None
        if c:
            comb[k] = c[1]
            continue
        x = cm.painel_produtor(d["var"][k].loc[:o], d["produtor"][k][d["produtor"][k].index.to_period("M") <= o])
        # a última semana do mês da origem dá o carrego do mês seguinte
        g = d["produtor"][k][d["produtor"][k].index.to_period("M") == o]
        n = len(x.loc["2016-10":o].dropna(subset=["y", "fim"]))
        if len(g) and n >= 20:
            comb[k] = float(cm.ajustar_produtor(x, o + 1, ("fim",)) @ [1.0, 100 * np.log(g.iloc[-1] / g.mean())])
        else:
            comb[k] = float(d["var"][k].loc[:o].mean())
    lin = {}
    for h in range(1, meses + 1):
        t = o + h
        z = {}
        for k in v.columns:
            if k == "energia":      # só a bandeira do mês seguinte é conhecida
                z[k] = em.prever(ene, t, r, dband=None if h == 1 else 0.0)
            elif k in comb:
                z[k] = comb[k] if h == 1 else INFLACAO_MES
            elif k == "plano":
                z[k] = float(v[k].loc[:o].iloc[-1])
            else:
                z[k] = _sazonal(v[k], o, t, 3 if k == "farmaceuticos" else 5)
        lin[t] = z
    return pd.DataFrame(lin).T[list(v.columns)]


def agregar(p, w):
    """Administrados pela média dos itens.

    Parameters
    ----------
    p : pandas.DataFrame
        Saída de `projetar_itens`.
    w : pandas.Series
        Pesos dos itens no último IPCA.

    Returns
    -------
    pandas.Series
        % ao mês.
    """
    return (p * w[p.columns]).sum(axis=1) / w[p.columns].sum()


def trimestres(mensal, adm):
    """Trimestres dessazonalizados e anualizados da projeção mensal.

    Parameters
    ----------
    mensal : pandas.Series
        Projeção, % ao mês, a partir do primeiro mês de um trimestre.
    adm : pandas.Series
        Administrados observados até a origem, % ao mês (índice de datas).

    Returns
    -------
    numpy.ndarray
        % a.a.
    """
    from qpm.dados import fatores_sazonais
    f = fatores_sazonais(adm.dropna())
    x = mensal.to_numpy() - np.array([f[t.month] for t in mensal.index])
    return np.array([pc.anualizar(x[i:i + 3]) for i in range(0, len(x) // 3 * 3, 3)])


def prever(d, v, w, q):
    """Projeção de `satelites.precos_comum.H` trimestres a partir de um trimestre completo.

    Parameters
    ----------
    d : dict
        Saída de `coleta`.
    v, w : pandas.DataFrame
        Saída de `itens_completos`.
    q : pandas.Period
        Trimestre de origem.

    Returns
    -------
    numpy.ndarray
        % a.a.
    """
    o = q.asfreq("M", "end")
    return trimestres(agregar(projetar_itens(d, v, o, 3 * pc.H), w.loc[o]), d["grupos"]["adm"].loc[:o.to_timestamp()])

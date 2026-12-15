"""Dados comuns dos satélites de inflação por grupo (alimentos e
administrados; serviços e salários).

Monta uma base trimestral com os grupos do IPCA (tri anualizados e
dessazonalizados, como no pipeline do QPM) e os determinantes: commodities do
IC-Br em reais, câmbio, IGP-M, rendimento nominal do trabalho, desocupação e
expectativa de inflação do Focus. Só dados públicos (BCB SGS e Focus).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as D

SGS = {"alim": 27864, "ind": 27863, "serv": 10844, "adm": 4449, "ipca": 433,
       "icbr_agro": 27575, "icbr_metal": 27576, "icbr_energia": 27577, "ptax": 3698, "igpm": 189,
       "rendimento": 24382, "desocupacao": 24369}
"""Séries mensais do SGS: grupos do IPCA (%), IC-Br em reais (índices), PTAX (R$/US$), IGP-M (%),
rendimento real habitual (R$) e desocupação (%)."""

COVID = ("2020Q1", "2021Q4")
"""Trimestres fora da estimação e dos alvos da avaliação."""


def fora_covid(idx):
    """Máscara dos trimestres de 2020–21.

    Parameters
    ----------
    idx : pandas.PeriodIndex
        Trimestres.

    Returns
    -------
    numpy.ndarray of bool
    """
    return np.asarray((idx >= pd.Period(COVID[0], freq="Q")) & (idx <= pd.Period(COVID[1], freq="Q")))


def coleta():
    """Baixa as séries mensais (com cópia local) e a expectativa Focus 12 meses.

    Returns
    -------
    mensal : dict of pandas.Series
        Séries mensais de `SGS` e ``exp`` (Focus, IPCA 12 meses à frente,
        mediana suavizada, média do mês, %).
    fontes : dict
        Fonte efetiva de cada série.
    """
    mensal, fontes = {}, {}
    for k, c in SGS.items():
        mensal[k], fontes[k] = D.serie_sgs(c, "01/01/2004")
    try:
        f = D.olinda("ExpectativasMercadoInflacao12Meses", "Indicador eq 'IPCA' and Suavizada eq 'S' and baseCalculo eq 0", "Data,Mediana")
        s = f.assign(Data=pd.to_datetime(f["Data"])).set_index("Data")["Mediana"].sort_index()
        mensal["exp"] = s.resample("MS").mean()
        D.salvar_cache("focus_ipca12m", mensal["exp"])
        fontes["exp"] = "BCB Focus (Olinda), IPCA 12 meses"
    except Exception as e:  # noqa: BLE001
        mensal["exp"] = D.ler_cache("focus_ipca12m")
        fontes["exp"] = f"cópia local do Focus 12 meses ({e})"
    return mensal, fontes


def trimestral(mensal: dict):
    """Base trimestral dos satélites de inflação por grupo.

    Parameters
    ----------
    mensal : dict of pandas.Series
        Saída de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Trimestral (índice ``Period``), só trimestres com os grupos completos:
        ``alim``, ``ind``, ``serv``, ``adm`` (tri anualizado, dessazonalizado,
        % a.a.); ``dl_agro``, ``dl_metal``, ``dl_energia``, ``dl_ptax``
        (400 × variação do log da média do trimestre, % a.a.); ``igpm`` (12
        meses no fim do trimestre, %); ``salario`` (rendimento nominal
        habitual, tri anualizado e dessazonalizado, % a.a.); ``u``
        (desocupação dessazonalizada, média do trimestre, %) e ``exp``
        (Focus 12 meses, média do trimestre, %).
    """
    from blocos.inflacao_grupos import trimestral as grupos
    from qpm.dados import dessazonalizar
    from satelites.trabalho.trabalho_modelo import dessaz
    q = grupos({g: mensal[g] for g in ["alim", "ind", "serv", "adm"]})
    def media_tri(s):
        s = s.dropna(); g = s.groupby(s.index.to_period("Q"))
        return g.mean()[g.count() == 3]
    for k, c in [("icbr_agro", "dl_agro"), ("icbr_metal", "dl_metal"), ("icbr_energia", "dl_energia"), ("ptax", "dl_ptax")]:
        q[c] = 400 * np.log(media_tri(mensal[k])).diff()
    ig = mensal["igpm"].dropna()
    ig12 = (100 * ((1 + ig / 100).rolling(12).apply(np.prod, raw=True) - 1))
    q["igpm"] = ig12.groupby(ig12.index.to_period("Q")).last()
    # rendimento nominal = real × índice do IPCA; variação mensal dessazonalizada
    p = (1 + mensal["ipca"] / 100).cumprod()
    nom = (mensal["rendimento"] * p.reindex(mensal["rendimento"].index)).dropna()
    dsa = dessazonalizar(100 * np.log(nom).diff().dropna())
    gq = dsa.groupby(dsa.index.to_period("Q"))
    q["salario"] = (4 * gq.sum()[gq.count() == 3])
    u, _ = dessaz(mensal["desocupacao"])
    q["u"] = media_tri(u)
    q["exp"] = media_tri(mensal["exp"])
    return q.sort_index()


def nucleo(df):
    """Núcleo (industriais + serviços) com os pesos de `qpm.modelo.PESOS_GRUPOS`.

    Parameters
    ----------
    df : pandas.DataFrame
        Com ``ind`` e ``serv``, % a.a.

    Returns
    -------
    pandas.Series
    """
    from qpm.modelo import PESOS_GRUPOS as w
    return (w["ind"] * df["ind"] + w["serv"] * df["serv"]) / (w["ind"] + w["serv"])


def nao_nucleo(df):
    """Não-núcleo (alimentação no domicílio + administrados) com os pesos fixos.

    Parameters
    ----------
    df : pandas.DataFrame
        Com ``alim`` e ``adm``, % a.a.

    Returns
    -------
    pandas.Series
    """
    from qpm.modelo import PESOS_GRUPOS as w
    return (w["alim"] * df["alim"] + w["adm"] * df["adm"]) / (w["alim"] + w["adm"])

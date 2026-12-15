"""PIB nominal e deflator implícito, a partir da projeção do QPM.

O QPM projeta o PIB real e o IPCA. O PIB nominal sai deles e do deflator:

- **Deflator** = IPCA médio do ano + diferença média entre o deflator e o
  IPCA médio (`spread`). A diferença varia com os termos de troca (foi de
  +4,8 p.p. em 2021 e −1,5 p.p. em 2015); sem um satélite de commodities,
  o bloco usa a mediana dos últimos `JANELA` anos publicados, recalculada a
  cada vintage.
- **IPCA médio do ano**: crescimento da média anual do nível de preços,
  reconstruído do IPCA tri anualizado (histórico e projeção).
- **PIB nominal** do ano = PIB nominal do ano anterior × (1 + crescimento
  real) × (1 + deflator), a partir do último ano publicado pelo IBGE.

Fontes: PIB nominal anual (BCB SGS 1207, R$ correntes), crescimento real
anual (SGS 7326) e IPCA mensal (SGS 433). Bloco a jusante: não volta para a
projeção ([ADR 0022](../../adr/0022-blocos-a-jusante.md)).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

JANELA = 10
"""Número de anos publicados na mediana da diferença deflator − IPCA médio."""

SGS_NOMINAL, SGS_REAL, SGS_IPCA = 1207, 7326, 433
"""Códigos do SGS: PIB nominal anual (R$), crescimento real anual (%) e IPCA mensal (%)."""


def insumos():
    """Histórico anual do PIB nominal, do deflator e do IPCA médio.

    Baixa do SGS com cópia local (`fpas.dados.serie_sgs`).

    Returns
    -------
    dict
        ``ultimo_ano`` (último ano com PIB nominal publicado), ``historico``
        (lista de ``{ano, pib_nominal (R$ bilhões), real (%), deflator (%),
        ipca_medio (%), spread (p.p.)}`` dos últimos `JANELA` + 2 anos),
        ``spread`` (mediana da diferença deflator − IPCA médio nos últimos
        `JANELA` anos, p.p.), ``janela`` (primeiro e último ano da mediana) e
        ``fontes``.
    """
    from fpas import dados as D
    nom, f1 = D.serie_sgs(SGS_NOMINAL)
    real, f2 = D.serie_sgs(SGS_REAL)
    ipca, f3 = D.serie_sgs(SGS_IPCA)
    return montar_insumos(nom, real, ipca, {"pib_nominal": f1, "pib_real": f2, "ipca": f3})


def montar_insumos(nominal: pd.Series, real: pd.Series, ipca: pd.Series, fontes=None):
    """Monta os insumos a partir das séries (sem rede; usado nos testes).

    Parameters
    ----------
    nominal : pandas.Series
        PIB nominal anual, R$ correntes, indexado por data (1º de janeiro).
    real : pandas.Series
        Crescimento real anual do PIB, %, indexado por data.
    ipca : pandas.Series
        IPCA mensal, variação % no mês, indexado por data.
    fontes : dict, optional
        Fonte efetiva de cada série.

    Returns
    -------
    dict
        Ver `insumos`.
    """
    n = nominal.copy(); n.index = pd.DatetimeIndex(n.index).year
    r = real.copy(); r.index = pd.DatetimeIndex(r.index).year
    nivel = (1 + ipca / 100).cumprod()
    m = nivel.groupby(pd.DatetimeIndex(nivel.index).year)
    media = m.mean()[m.count() == 12]
    ipm = (media / media.shift(1) - 1) * 100
    defl = ((n / n.shift(1)) / (1 + r / 100) - 1) * 100
    df = pd.DataFrame({"pib_nominal": n / 1e9, "real": r, "deflator": defl, "ipca_medio": ipm}).dropna()
    df["spread"] = df["deflator"] - df["ipca_medio"]
    ult = int(df.index.max())
    jan = df.loc[ult - JANELA + 1:ult, "spread"]
    hist = [{"ano": int(a), **{k: round(float(v), 4) for k, v in l.items()}} for a, l in df.tail(JANELA + 2).iterrows()]
    return {"ultimo_ano": ult, "historico": hist, "spread": round(float(jan.median()), 4),
            "janela": [int(jan.index.min()), ult], "fontes": fontes or {}}


def ipca_medio(trimestres, dla_cpi):
    """IPCA médio de cada ano a partir do IPCA tri anualizado.

    Parameters
    ----------
    trimestres : list of str
        Trimestres (``"2026Q3"``), histórico e projeção.
    dla_cpi : list of float
        IPCA tri anualizado, dessazonalizado, % a.a. comum, alinhado.

    Returns
    -------
    dict
        ``{ano: %}``: crescimento da média anual do nível de preços, para os
        anos com os quatro trimestres e o ano anterior completo.
    """
    nivel, nv = [], 1.0
    for g in dla_cpi:
        nv *= 1.0 if g is None else (1 + float(g) / 100) ** 0.25
        nivel.append(nv)
    s = pd.Series(nivel, index=[int(q[:4]) for q in trimestres])
    c = s.groupby(level=0).count()
    med = s.groupby(level=0).mean()[c == 4]
    out = {}
    for a in med.index:
        if a - 1 in med.index:
            out[int(a)] = float((med[a] / med[a - 1] - 1) * 100)
    return out


def projetar(ins: dict, trimestres, series, anual):
    """PIB nominal e deflator dos anos projetados.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres : list of str
        Trimestres do histórico e da projeção.
    series : dict of list
        ``DLA_CPI`` (IPCA tri anualizado, %), alinhado a `trimestres`.
    anual : list of dict
        Tabela anual do QPM (`rodada.tabela_anual`), para o crescimento real
        (``pib``, %).

    Returns
    -------
    list of dict
        Um ano por linha, do primeiro depois de ``ultimo_ano``: ``ano``,
        ``real`` (%), ``ipca_medio`` (%), ``deflator`` (%), ``nominal`` (%,
        crescimento) e ``pib_nominal`` (R$ bilhões).
    """
    ipm = ipca_medio(trimestres, series["DLA_CPI"])
    real = {l["ano"]: l["pib"] for l in anual if l.get("pib") is not None}
    prev = next(l["pib_nominal"] for l in ins["historico"] if l["ano"] == ins["ultimo_ano"])
    out = []
    a = ins["ultimo_ano"] + 1
    while a in real and a in ipm:
        d = ipm[a] + ins["spread"]
        nom = ((1 + real[a] / 100) * (1 + d / 100) - 1) * 100
        prev = prev * (1 + nom / 100)
        out.append({"ano": a, "real": round(real[a], 2), "ipca_medio": round(ipm[a], 2), "deflator": round(d, 2),
                    "nominal": round(nom, 2), "pib_nominal": round(prev, 1)})
        a += 1
    return out

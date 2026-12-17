"""Bloco de energia no QPM: calibração e teste (ADR 0056).

1. **Repasse do petróleo aos combustíveis do IPCA:** regressão mensal da
   variação de gasolina, diesel e gás de botijão no IPCA (SIDRA 1419 e 7060)
   na variação do Brent em reais no mês e nos três anteriores, por regime de
   preços da Petrobras (controle até set/2016, paridade de importação até
   abr/2023, estratégia comercial desde mai/2023).
2. **Calibração de ``a_oil``:** soma dos repasses do regime atual ponderados
   pelos pesos dos itens no IPCA, dividida pelo peso do não-núcleo
   (``1 − w_x``): o efeito de 1% a mais no petróleo real em reais sobre o
   não-núcleo, nas mesmas unidades (variação anualizada).
3. **Processo do petróleo:** AR(1) da variação real do Brent (descontado o CPI
   dos EUA), trimestral, anualizada.
4. **Pseudo-OOS:** IPCA, Selic e PIB com e sem o bloco, como em
   `analises.teste_fase5`.

Uso: ``python -m analises.teste_energia``
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados
from qpm import dados as qd
from qpm import modelo as M

ITENS = {7657: "gasolina", 7659: "diesel", 7482: "glp"}
"""Itens do IPCA (classificação 315) ligados ao petróleo."""

REGIMES = {"controle": ("2012-01", "2016-09"), "paridade": ("2016-10", "2023-04"), "atual": ("2023-05", None)}
"""Regimes de preço da Petrobras."""


def itens_ipca():
    """Variação mensal (%) e peso (%) dos itens de `ITENS` no IPCA, desde 2012.

    Returns
    -------
    tuple of pandas.DataFrame
        Variação e peso, mensais, uma coluna por item.
    """
    out = []
    for v in (63, 66):
        fr = [fdados.sidra(t, v, 315, list(ITENS)) for t in (1419, 7060)]
        x = pd.concat(fr)
        x["item"] = x["categoria"].map(ITENS)
        p = x.pivot_table(index="periodo", columns="item", values="valor")
        p.index = pd.PeriodIndex([f"{s[:4]}-{s[4:]}" for s in p.index], freq="M")
        out.append(p.sort_index())
    return out[0], out[1]


def brent_reais():
    """Variação mensal do Brent em reais, 100·Δlog (EIA e PTAX média).

    Returns
    -------
    pandas.Series
        Mensal (``PeriodIndex``).
    """
    br = qd.brent_diario().resample("MS").mean().to_period("M")
    fx = fdados.serie_sgs(3698)[0]
    fx = pd.Series(fx.values, index=pd.DatetimeIndex(fx.index).to_period("M"))
    return (100 * np.log(br * fx)).diff()


def repasses(var, oil):
    """Repasse acumulado em 0–3 meses por item e regime.

    Parameters
    ----------
    var : pandas.DataFrame
        Variação mensal dos itens (%).
    oil : pandas.Series
        Saída de `brent_reais`.

    Returns
    -------
    pandas.DataFrame
        Linhas por item, colunas por regime: soma dos coeficientes.
    """
    out = {}
    for item in ITENS.values():
        for reg, (ini, fim) in REGIMES.items():
            D = pd.DataFrame({"y": var[item], **{f"o{k}": oil.shift(k) for k in range(4)}}).loc[ini:fim].dropna()
            m = sm.OLS(D["y"], sm.add_constant(D.drop(columns="y"))).fit()
            out[(item, reg)] = float(m.params.drop("const").sum())
    return pd.Series(out).unstack()


def calibrar(rep, peso):
    """``a_oil`` pelo regime atual e pelos pesos dos últimos 12 meses.

    Parameters
    ----------
    rep : pandas.DataFrame
        Saída de `repasses`.
    peso : pandas.DataFrame
        Pesos mensais dos itens no IPCA (%).

    Returns
    -------
    float
        Efeito de 1 p.p. de variação real anualizada do petróleo em reais
        sobre o não-núcleo anualizado.
    """
    w = peso.iloc[-12:].mean() / 100
    return float((w * rep["atual"]).sum() / (1 - M.PARAMETROS["w_x"]))


def processo_petroleo():
    """AR(1) da variação real anualizada do Brent, trimestral, desde 2004.

    Returns
    -------
    dict
        ``rho`` e ``dp`` (desvio da inovação, p.p.).
    """
    br = qd.brent_diario().resample("QS").mean().to_period("Q")
    cpi = fdados.serie_fred("CPIAUCSL")[0]
    cpi = pd.Series(cpi.values, index=pd.DatetimeIndex(cpi.index)).resample("QS").mean().to_period("Q")
    r = (400 * np.log(br / cpi).diff()).loc["2004Q1":].dropna()
    x, y = r.shift(1).dropna(), r.iloc[1:]
    b = np.polyfit(x.values, y.values, 1)
    return {"rho": float(b[0]), "dp": float(np.std(y.values - np.polyval(b, x.values)))}


def main():
    """Linha de comando: ``python -m analises.teste_energia``."""
    var, peso = itens_ipca()
    oil = brent_reais()
    rep = repasses(var, oil)
    print("Repasse acumulado em 0–3 meses (p.p. por 1% de Brent em reais)")
    print(rep.round(3).to_string())
    print("\nPeso médio nos últimos 12 meses (%):", peso.iloc[-12:].mean().round(2).to_dict())
    print(f"a_oil calibrado: {calibrar(rep, peso):.4f}")
    print("Processo do petróleo:", {k: round(v, 3) for k, v in processo_petroleo().items()})
    from . import teste_curva_is as T
    from . import teste_fase5 as F
    _, base = T.ler_base()
    if "L_POIL" not in base or base["L_POIL"].isna().all():
        br = qd.brent_diario().resample("MS").mean()
        b = br.groupby(br.index.to_period("Q")).mean()
        base["BRENT"] = b.reindex(base.index)
        base["L_POIL"] = 100 * np.log(base["BRENT"])
    r = F.avaliar(["sem_petroleo"], base=base)
    for v in ("ipca", "selic", "pib"):
        print(f"\n{v}"); print(r[r["var"] == v].pivot(index="variante", columns="h", values=["rmse", "vies", "p"]).round(2).to_string())


if __name__ == "__main__":
    main()

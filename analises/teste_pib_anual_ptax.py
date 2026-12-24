"""Testes do PIB anual na definição do IBGE e da PTAX do mês em curso.

**PIB anual.** Compara, com o PIB do ano sem ajuste sazonal (SIDRA 1620), a
média da série dessazonalizada (conta atual) e o encadeamento: cada trimestre
por sair é o mesmo trimestre do ano anterior, sem ajuste, vezes a variação em 4
trimestres da dessazonalizada. A variante "bissexto" soma, no 1º trimestre, o
efeito do dia a mais (e o tira no ano seguinte), estimado só com o passado. As
variações dessazonalizadas são as finais: o teste mede a conversão, não a
projeção do PIB.

**PTAX.** Erro da média do trimestre estimada com os dias já disponíveis,
por mês do trimestre: só os meses fechados (conta atual), meses com o mês em
curso, e os dias que faltam pela última cotação.

Uso: ``python -m analises.teste_pib_anual_ptax``
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas.dados import com_copia, sgs_janelas, tabela_sidra


def _trimestral(tabela, variavel):
    t, _ = tabela_sidra(f"lab_{tabela}", tabela, variavel, 11255, [90707])
    t = t.dropna(subset=["valor"])
    p = t["periodo"].astype(str)
    return pd.Series(t["valor"].astype(float).to_numpy(), index=pd.PeriodIndex([f"{a[:4]}Q{int(a[4:])}" for a in p], freq="Q"))


def crescimento(nivel):
    """Crescimento da média anual, só nos anos com quatro trimestres.

    Parameters
    ----------
    nivel : pandas.Series
        Índice trimestral (``PeriodIndex``).

    Returns
    -------
    pandas.Series
        % por ano.
    """
    g = nivel.groupby(nivel.index.year)
    return 100 * g.mean()[g.count() == 4].pct_change()


def bissexto(periodos):
    """Dia a mais do 1º trimestre na variação em 4 trimestres.

    Parameters
    ----------
    periodos : iterable of pandas.Period
        Trimestres.

    Returns
    -------
    pandas.Series
        1 no 1º trimestre de ano bissexto, −1 no do ano seguinte, 0 no resto.
    """
    return pd.Series([(t.quarter == 1) * (float(t.year % 4 == 0) - float(t.year % 4 == 1)) for t in periodos], index=periodos)


def encadear(nsa, sa, ano, conhecidos, efeito=0.0):
    """Crescimento do ano com `conhecidos` trimestres publicados.

    Parameters
    ----------
    nsa, sa : pandas.Series
        PIB trimestral sem e com ajuste sazonal (índices).
    ano : int
        Ano projetado.
    conhecidos : int
        Trimestres do ano já publicados (0 a 3).
    efeito : float
        Efeito do dia a mais no 1º trimestre, %.

    Returns
    -------
    float
        Crescimento da média anual, %.
    """
    n = nsa.copy()
    for q in range(conhecidos + 1, 5):
        t = pd.Period(f"{ano}Q{q}")
        n[t] = n[t - 4] * sa[t] / sa[t - 4] * np.exp(efeito * bissexto([t])[t] / 100)
    return crescimento(n[:f"{ano}Q4"])[ano]


def teste_pib(anos=range(2010, 2026)):
    """Erro da conversão do PIB anual para a definição do IBGE.

    Parameters
    ----------
    anos : iterable of int
        Anos avaliados.

    Returns
    -------
    pandas.DataFrame
        RMSE em p.p., conta × número de trimestres já publicados.
    """
    nsa, sa = _trimestral(1620, 583), _trimestral(1621, 584)
    real = crescimento(nsa)
    dif = 100 * (np.log(nsa).diff(4) - np.log(sa).diff(4)).dropna()["1999Q1":]
    b = bissexto(dif.index)
    linhas = []
    for a in anos:
        passado = dif.index.year < a
        ef = float((dif[passado] * b[passado]).sum() / (b[passado] ** 2).sum())
        for k in range(4):
            linhas += [("média dessazonalizada (atual)", k, crescimento(sa)[a] - real[a]),
                       ("encadeado", k, encadear(nsa, sa, a, k) - real[a]),
                       ("encadeado, com bissexto", k, encadear(nsa, sa, a, k, ef) - real[a])]
    d = pd.DataFrame(linhas, columns=["conta", "conhecidos", "erro"])
    return d.groupby(["conta", "conhecidos"])["erro"].apply(lambda e: np.sqrt((e ** 2).mean())).unstack()


def teste_ptax(ate="2026Q3"):
    """Erro da média do trimestre estimada com os dias disponíveis.

    Parameters
    ----------
    ate : str
        Último trimestre avaliado.

    Returns
    -------
    pandas.DataFrame
        RMSE em %, conta × mês do trimestre em que se está.
    """
    x, _ = com_copia("lab_ptax", lambda: sgs_janelas(1, "2003-10-01"), "BCB SGS 1")
    linhas = []
    for q, s in x["2004-01-01":].groupby(x["2004-01-01":].index.to_period("Q")):
        if q > pd.Period(ate):
            continue
        ms = s.resample("MS").mean()
        for n in range(5, len(s), 5):
            k, comp = s.iloc[:n], s.copy()
            comp.iloc[n:] = k.iloc[-1]
            mes, fechados = (k.index[-1].month - 1) % 3 + 1, ms[ms.index < k.index[-1].replace(day=1)]
            for nome, v in (("só meses fechados (atual)", fechados.mean() if len(fechados) else np.nan),
                            ("com o mês em curso", k.resample("MS").mean().mean()),
                            ("dias que faltam pela última cotação", comp.resample("MS").mean().mean())):
                linhas.append((nome, mes, 100 * (v / ms.mean() - 1)))
    d = pd.DataFrame(linhas, columns=["conta", "mes", "erro"])
    return d.groupby(["conta", "mes"])["erro"].apply(lambda e: np.sqrt((e ** 2).mean())).unstack()


if __name__ == "__main__":
    print("PIB anual, 2010–2025: RMSE em p.p., por trimestres já conhecidos")
    print(teste_pib().round(2).to_string())
    print("\nPTAX média do trimestre, 2004–2026: RMSE em %, por mês do trimestre")
    print(teste_ptax().round(2).to_string())

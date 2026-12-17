"""Modelo do satélite de atividade de alta frequência.

Dados que saem antes do IBC-Br: vendas de diesel e de combustíveis do ciclo
Otto (ANP), produção de veículos (Anfavea) e emplacamentos (Fenabrave), pelo
SGS, e a carga de energia diária do ONS.

* **Nowcast do IBC-Br** (variação sobre o mesmo mês do ano anterior, sem
  ajuste sazonal) por pontes diretas, uma por horizonte ``h`` (meses desde o
  último IBC-Br): ``y_t = a + ρ·y_{t−h} + b'x_t``, com os indicadores do mês
  que já saíram (`NIVEIS`, do mais completo ao só autorregressivo).
* **Índice de difusão**: parcela dos indicadores com a média de 3 meses da
  variação em 12 meses positiva.
* **Carga semanal** do ONS, como monitor: a carga anda com a temperatura e não
  melhora a ponte (ADR 0050).
"""
from __future__ import annotations

import io
from datetime import date, timedelta

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados

SGS = {"ibc": 24363, "veiculos": 1373, "emplacamentos": 7384}
"""SGS: IBC-Br sem ajuste (índice), produção de veículos (Anfavea, unidades) e
emplacamentos de veículos (Fenabrave, unidades), mensais."""

URL_ANP = ("https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/"
           "vendas-derivados-petroleo-e-etanol/vendas-combustiveis-m3-1990-2025.csv")
"""Vendas de combustíveis pelas distribuidoras, por UF e mês (ANP, m³)."""

URL_ONS = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/carga_energia_di/CARGA_ENERGIA_{ano}.csv"
"""Carga de energia diária por subsistema (ONS, MWmed)."""

NIVEIS = [("diesel e veículos", ["diesel", "veiculos"]), ("veículos e emplacamentos", ["veiculos", "emplacamentos"]),
          ("autorregressivo", [])]
"""Modelos em ordem de preferência: usa o primeiro cujos indicadores do mês já saíram."""

ROTULOS = {"diesel": "Vendas de diesel (ANP)", "otto": "Gasolina C e etanol hidratado (ANP)",
           "veiculos": "Produção de veículos (Anfavea)", "emplacamentos": "Emplacamentos (Fenabrave)",
           "carga": "Carga de energia (ONS)"}
"""Indicadores e fontes."""

INICIO = "2004-01-01"
"""Início da estimação."""

COVID = ("2020-03-01", "2021-12-01")
"""Meses fora da estimação e da avaliação."""

INICIO_OOS = "2012-01-01"
"""Primeiro mês avaliado fora da amostra."""

MESES_ANP = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]


def _anp():
    """Vendas mensais de diesel e do ciclo Otto (m³; etanol hidratado vezes 0,7)."""
    t = pd.read_csv(io.BytesIO(fdados.baixar(URL_ANP, timeout=300, navegador=True)), sep=";", decimal=",",
                    encoding="utf-8-sig")
    t["data"] = pd.to_datetime(dict(year=t["ANO"], month=t["MÊS"].map({m: i + 1 for i, m in enumerate(MESES_ANP)}), day=1))
    p = t.pivot_table(index="data", columns="PRODUTO", values="VENDAS", aggfunc="sum").sort_index()
    return p["ÓLEO DIESEL"], p["GASOLINA C"] + 0.7 * p["ETANOL HIDRATADO"]


def carga_ons(anos):
    """Carga diária do Sistema Interligado Nacional (soma dos subsistemas, MWmed).

    Parameters
    ----------
    anos : iterable of int
        Anos a baixar.

    Returns
    -------
    pandas.Series
        Diária.
    """
    fr = []
    for a in anos:
        try:
            fr.append(pd.read_csv(io.BytesIO(fdados.baixar(URL_ONS.format(ano=a), timeout=120)), sep=";"))
        except RuntimeError:
            if a < date.today().year:
                raise
    c = pd.concat(fr)
    c["data"] = pd.to_datetime(c["din_instante"].astype(str).str.slice(0, 10))
    return c.groupby("data")["val_cargaenergiamwmed"].sum().rename("valor")


def coleta(hoje=None):
    """Indicadores mensais e a carga diária, com cópia local.

    Parameters
    ----------
    hoje : datetime.date, optional
        Data de referência (para os anos da carga).

    Returns
    -------
    dict
        ``mensal`` (DataFrame com ``ibc``, ``veiculos``, ``emplacamentos``,
        ``diesel``, ``otto`` e ``carga``, níveis mensais), ``carga_diaria`` e
        ``fontes``.
    """
    hoje = hoje or date.today()
    out, fontes = {}, {}
    for k, c in SGS.items():
        out[k], fontes[ROTULOS.get(k, "IBC-Br sem ajuste")] = fdados.serie_sgs(c, "01/01/2002")
    memo = {}

    def anp(i):
        if "x" not in memo:
            memo["x"] = _anp()
        return memo["x"][i]
    out["diesel"], fontes[ROTULOS["diesel"]] = fdados.com_copia("anp_diesel", lambda: anp(0), "ANP, vendas das distribuidoras")
    out["otto"], fontes[ROTULOS["otto"]] = fdados.com_copia("anp_otto", lambda: anp(1), "ANP, vendas das distribuidoras")
    cd, fontes[ROTULOS["carga"]] = fdados.com_copia("ons_carga", lambda: carga_ons(range(2002, hoje.year + 1)),
                                                     "ONS, carga de energia diária")
    m = pd.DataFrame({k: pd.Series(v.values, index=pd.DatetimeIndex(v.index)) for k, v in out.items()})
    cdm = cd.copy()
    cdm.index = pd.DatetimeIndex(cdm.index)
    dias = cdm.resample("MS").count()
    m["carga"] = cdm.resample("MS").mean().where(dias >= 28)
    return {"mensal": m.sort_index(), "carga_diaria": cdm, "fontes": fontes}


def _pascoa(a):
    """Domingo de Páscoa (algoritmo de Meeus)."""
    b, c, d = a % 19, a // 100, a % 100
    e, f, g = c // 4, c % 4, (8 * c + 13) // 25
    h = (19 * b + c - e - g + 15) % 30
    i, k = d // 4, d % 4
    l_ = (32 + 2 * f + 2 * i - h - k) % 7
    m = (b + 11 * h + 19 * l_) // 433
    mes = (h + l_ - 7 * m + 90) // 25
    return date(a, mes, (h + l_ - 7 * m + 33 * mes + 19) % 32)


def dias_uteis(inicio="2000-01-01", fim="2030-12-31"):
    """Dias úteis por mês (segunda a sexta, menos os feriados nacionais).

    Feriados fixos, carnaval (segunda e terça), Sexta-Feira Santa, Corpus
    Christi e, desde 2024, 20 de novembro.

    Parameters
    ----------
    inicio, fim : str
        Intervalo.

    Returns
    -------
    pandas.Series
        Mensal (início do mês).
    """
    d = pd.date_range(inicio, fim, freq="D")
    fer = set()
    for a in range(d[0].year, d[-1].year + 1):
        p = _pascoa(a)
        fix = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (12, 25)] + ([(11, 20)] if a >= 2024 else [])
        fer |= {date(a, mm, dd) for mm, dd in fix} | {p - timedelta(days=48), p - timedelta(days=47),
                                                      p - timedelta(days=2), p + timedelta(days=60)}
    u = pd.Series([x.weekday() < 5 and x.date() not in fer for x in d], index=d)
    return u.resample("MS").sum().astype(float)


def variacoes(m):
    """Variação sobre o mesmo mês do ano anterior (%), por indicador.

    Parameters
    ----------
    m : pandas.DataFrame
        ``mensal`` de `coleta`.

    Returns
    -------
    pandas.DataFrame
        Mesmas colunas, mais ``du`` (variação dos dias úteis, %).
    """
    x = 100 * (m / m.shift(12) - 1)
    du = dias_uteis(str(m.index.min().date()), str((m.index.max() + pd.DateOffset(months=12)).date()))
    x["du"] = (100 * (du / du.shift(12) - 1)).reindex(x.index)
    return x


def _covid(i):
    return (i >= pd.Timestamp(COVID[0])) & (i <= pd.Timestamp(COVID[1]))


def ponte(X, h, regs, ate):
    """Ponte direta do IBC-Br para o horizonte `h`.

    Parameters
    ----------
    X : pandas.DataFrame
        Saída de `variacoes`.
    h : int
        Meses entre o último IBC-Br e o mês-alvo.
    regs : list of str
        Indicadores do mês-alvo.
    ate : pandas.Timestamp
        Último mês-alvo na estimação.

    Returns
    -------
    statsmodels regression results
        MQO de ``ibc`` em constante, ``ibc`` defasado `h` meses e `regs`
        (mais ``du``), sem os meses da COVID.
    """
    D = pd.DataFrame({"y": X["ibc"], "yl": X["ibc"].shift(h), "du": X["du"]})
    for r in regs:
        D[r] = X[r]
    tr = D[(D.index >= pd.Timestamp(INICIO)) & (D.index <= ate) & ~_covid(D.index)].dropna()
    return sm.OLS(tr["y"], sm.add_constant(tr.drop(columns="y"))).fit()


def prever(X, t, h, regs, ate=None):
    """Previsão do IBC-Br do mês `t` com a ponte estimada até `ate`.

    Parameters
    ----------
    X : pandas.DataFrame
        Saída de `variacoes`.
    t : pandas.Timestamp
        Mês-alvo.
    h : int
        Meses entre o último IBC-Br e `t`.
    regs : list of str
        Indicadores do mês-alvo.
    ate : pandas.Timestamp, optional
        Último mês-alvo na estimação; padrão, ``t − h``.

    Returns
    -------
    float
        Variação sobre o mesmo mês do ano anterior, %.
    """
    r = ponte(X, h, regs, ate if ate is not None else t - pd.DateOffset(months=h))
    x = {"const": 1.0, "yl": X["ibc"].shift(h).loc[t], "du": X["du"].loc[t], **{k: X[k].loc[t] for k in regs}}
    return float(sum(r.params[k] * x[k] for k in r.params.index))


def nivel_disponivel(X, t):
    """Primeiro modelo de `NIVEIS` com todos os indicadores do mês `t`.

    Parameters
    ----------
    X : pandas.DataFrame
        Saída de `variacoes`.
    t : pandas.Timestamp
        Mês.

    Returns
    -------
    tuple
        Nome do modelo e lista de indicadores.
    """
    for nome, regs in NIVEIS:
        if all(np.isfinite(X[r].get(t, np.nan)) for r in regs):
            return nome, regs
    return NIVEIS[-1]


def nowcast(X, ate_mes=None):
    """IBC-Br dos meses depois do último divulgado.

    Parameters
    ----------
    X : pandas.DataFrame
        Saída de `variacoes`.
    ate_mes : pandas.Timestamp, optional
        Último mês a prever; padrão, o último com algum indicador de
        `NIVEIS` (ou o seguinte ao último IBC-Br).

    Returns
    -------
    list of dict
        Por mês: ``mes``, ``h``, ``modelo``, ``ibc`` (%), ``dp`` (desvio do
        resíduo da ponte, p.p.).
    """
    ult = X["ibc"].dropna().index[-1]
    com = [X[r].dropna().index[-1] for _, regs in NIVEIS for r in regs]
    fim = ate_mes or max(com + [ult + pd.DateOffset(months=1)])
    if fim > X.index.max():
        X = X.reindex(pd.date_range(X.index.min(), fim, freq="MS"))
        du = dias_uteis(str(X.index.min().date()), str((fim + pd.offsets.MonthEnd(0)).date()))
        X["du"] = (100 * (du / du.shift(12) - 1)).reindex(X.index)
    out = []
    t = ult + pd.DateOffset(months=1)
    while t <= fim:
        h = (t.year - ult.year) * 12 + t.month - ult.month
        nome, regs = nivel_disponivel(X, t)
        r = ponte(X, h, regs, ult)
        x = {"const": 1.0, "yl": X["ibc"].shift(h).loc[t], "du": X["du"].loc[t], **{k: X[k].loc[t] for k in regs}}
        out.append({"mes": f"{t:%Y-%m}", "h": h, "modelo": nome, "ibc": float(sum(r.params[k] * x[k] for k in r.params.index)),
                    "dp": float(np.sqrt(r.mse_resid))})
        t += pd.DateOffset(months=1)
    return out


def avaliar(X, horizontes=(1, 2)):
    """Avaliação fora da amostra de cada modelo de `NIVEIS` por horizonte.

    Parameters
    ----------
    X : pandas.DataFrame
        Saída de `variacoes`.
    horizontes : tuple of int
        Meses desde o último IBC-Br.

    Returns
    -------
    list of list
        Linhas: horizonte, modelo, RMSE do modelo, RMSE do passeio aleatório
        (a última variação divulgada), p de Diebold-Mariano, meses (p.p.).
    """
    from fpas import avaliacao as fav

    lin = []
    alvo = X["ibc"].dropna().index
    for h in horizontes:
        for nome, regs in NIVEIS:
            E, R = [], []
            for t in alvo[alvo >= pd.Timestamp(INICIO_OOS)]:
                if _covid(t) or _covid(t - pd.DateOffset(months=h)):
                    continue
                if not all(np.isfinite(X[r].get(t, np.nan)) for r in regs) or not np.isfinite(X["ibc"].shift(h).get(t, np.nan)):
                    continue
                E.append(prever(X, t, h, regs) - X["ibc"][t])
                R.append(X["ibc"].shift(h)[t] - X["ibc"][t])
            dm = fav.diebold_mariano(E, R, h)
            lin.append([h, nome, fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"], len(E)])
    return lin


def difusao(X, indicadores=("diesel", "otto", "veiculos", "emplacamentos", "carga")):
    """Índice de difusão: % dos indicadores com a variação em 12 meses (média de 3 meses) positiva.

    Parameters
    ----------
    X : pandas.DataFrame
        Saída de `variacoes`.
    indicadores : tuple of str
        Indicadores considerados.

    Returns
    -------
    pandas.Series
        Mensal, %, só nos meses com pelo menos três indicadores.
    """
    m3 = X[list(indicadores)].rolling(3, min_periods=3).mean()
    n = m3.notna().sum(axis=1)
    return (100 * (m3 > 0).sum(axis=1) / n).where(n >= 3)


def carga_semanal(cd, semanas=52):
    """Carga semanal sobre a mesma semana do ano anterior (%), média de 4 semanas.

    Parameters
    ----------
    cd : pandas.Series
        Carga diária (`carga_ons`).
    semanas : int, default 52
        Semanas mostradas.

    Returns
    -------
    pandas.Series
        Semanal (domingo), %.
    """
    w = cd.resample("W").mean()
    w = w[cd.resample("W").count() == 7]
    v = 100 * (w / w.shift(52) - 1)
    return v.rolling(4).mean().dropna().iloc[-semanas:]

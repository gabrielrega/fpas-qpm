"""Modelo do satélite de eletricidade e hidrologia.

* **Reservatórios:** energia armazenada (EAR) do Sistema Interligado
  Nacional, soma dos subsistemas do ONS, % da capacidade, diária; posição
  contra o mesmo dia dos anos anteriores.
* **Energia elétrica no IPCA:** regressão mensal da variação do item energia
  elétrica residencial (SIDRA 1419 e 7060) em dummies de mês (reajustes
  sazonais) e na variação do adicional de bandeira tarifária, que a Aneel
  publica antes do mês (``premissas.toml``). O bônus de Itaipu volta no mês
  seguinte (ADR 0068). Projeção de 3 meses com a última bandeira parada.
"""
from __future__ import annotations

import io
import tomllib
import unicodedata
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados

URL_EAR = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/ear_subsistema_di/EAR_DIARIO_SUBSISTEMA_{ano}.csv"
"""EAR diária por subsistema (ONS, dados abertos)."""

ITEM = 7485
"""Energia elétrica residencial no IPCA (classificação 315)."""

PREMISSAS = Path(__file__).resolve().parent / "premissas.toml"
"""Bandeiras tarifárias e meses com bônus de Itaipu."""

INICIO_OOS = "2016-01"
"""Primeiro mês da avaliação fora da amostra."""


def _ear(anos):
    fr = []
    for a in anos:
        try:
            fr.append(pd.read_csv(io.BytesIO(fdados.baixar(URL_EAR.format(ano=a), timeout=120)), sep=";"))
        except RuntimeError:
            if a < date.today().year:
                raise
    e = pd.concat(fr)
    e["data"] = pd.to_datetime(e["ear_data"].astype(str).str.slice(0, 10))
    g = e.groupby("data")[["ear_verif_subsistema_mwmes", "ear_max_subsistema"]].sum()
    return (100 * g.iloc[:, 0] / g.iloc[:, 1]).rename("valor")


def coleta(hoje=None):
    """EAR do SIN e energia elétrica no IPCA, com cópia local.

    Parameters
    ----------
    hoje : datetime.date, optional
        Data de referência.

    Returns
    -------
    dict
        ``bandeiras`` (saída de `bandeiras_aneel`), ``ear`` (diária, %), ``energia`` (variação mensal no IPCA, %),
        ``peso`` (peso no IPCA, %, último) e ``fontes``.
    """
    hoje = hoje or date.today()
    fontes = {}
    ear, fontes["EAR"] = fdados.com_copia("ons_ear_sin", lambda: _ear(range(2002, hoje.year + 1)), "ONS, EAR diária por subsistema")
    ser = {}
    for v in (63, 66):
        fr = []
        for t in (1419, 7060):
            x, fontes[f"IPCA {t} v{v}"] = fdados.tabela_sidra(f"ipca_energia_{t}_{v}", t, v, 315, [ITEM])
            fr.append(x)
        x = pd.concat(fr)
        ser[v] = pd.Series(x["valor"].values, index=pd.PeriodIndex([f"{str(s)[:4]}-{str(s)[4:6]}" for s in x["periodo"]], freq="M")).sort_index()
    ear.index = pd.DatetimeIndex(ear.index)
    aneel, fontes["Bandeiras"] = bandeiras_aneel()
    return {"ear": ear, "bandeiras": aneel, "energia": ser[63], "peso": float(ser[66].dropna().iloc[-1]), "fontes": fontes}


URL_ANEEL = ("https://dadosabertos.aneel.gov.br/dataset/7f43a020-6dc5-44b8-80b4-d97eaa94436c/resource/"
             "0591b8f6-fe54-437b-b72b-1aa2efd46e42/download/bandeira-tarifaria-acionamento.csv")
"""Bandeira acionada em cada mês (dados abertos da Aneel)."""

CORES = ("verde", "amarela", "vermelha 1", "vermelha 2", "escassez hídrica")
"""Bandeiras, na ordem do código guardado na cópia local."""


def _acionamento():
    d = pd.read_csv(io.BytesIO(fdados.baixar(URL_ANEEL, tentativas=2, timeout=60, navegador=True)), sep=";", decimal=",", encoding="utf-8")
    nome = d["NomBandeiraAcionada"].map(lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip())
    cod = nome.map({"verde": 0, "amarela": 1, "vermelha p1": 2, "vermelha p2": 3, "escassez hidrica": 4})
    if cod.isna().any() or not len(d):
        raise ValueError(f"bandeira desconhecida: {sorted(set(nome[cod.isna()]))}")
    # código da cor × 1000 + adicional em R$/MWh
    return pd.Series(cod.to_numpy() * 1000 + d["VlrAdicionalBandeira"].to_numpy(float), index=pd.to_datetime(d["DatCompetencia"])).sort_index()


def bandeiras_aneel():
    """Bandeiras publicadas pela Aneel, com cópia local.

    Returns
    -------
    dados : pandas.DataFrame or None
        Mensal desde 2015: ``valor`` (R$ por 100 kWh) e ``cor``; ``None`` sem
        acesso nem cópia.
    fonte : str
        Fonte efetiva.
    """
    try:
        s, f = fdados.com_copia("aneel_bandeiras", _acionamento, "Aneel, dados abertos (acionamento das bandeiras)")
    except Exception as e:  # noqa: BLE001 — valem as digitadas
        return None, f"digitadas em premissas.toml (Aneel indisponível: {e})"
    return pd.DataFrame({"valor": ((s % 1000) / 10).to_numpy(), "cor": [CORES[int(v // 1000)] for v in s]},
                        index=pd.DatetimeIndex(s.index).to_period("M")), f


def bandeiras(caminho=PREMISSAS, aneel=None):
    """Adicional de bandeira tarifária por mês e meses com bônus de Itaipu.

    Parameters
    ----------
    caminho : pathlib.Path
        Arquivo de premissas.
    aneel : pandas.DataFrame, optional
        Saída de `bandeiras_aneel`: vale no lugar das digitadas, que ficam
        para os meses que ela ainda não tem.

    Returns
    -------
    adicional : pandas.DataFrame
        ``valor`` (R$ por 100 kWh) e ``cor``, mensal, de 2015 ao último mês
        digitado.
    bonus : list of pandas.Period
        Meses com o bônus na fatura.
    """
    p = tomllib.loads(Path(caminho).read_text(encoding="utf-8"))
    ini, lin = pd.Period("2015-01", freq="M"), {}
    for b in p["bandeiras"]:
        for m in pd.period_range(ini, b["ate"], freq="M"):
            lin[m] = {"valor": float(b["valor"]), "cor": b["cor"]}
        ini = pd.Period(b["ate"], freq="M") + 1
    d = pd.DataFrame(lin).T
    if aneel is not None:
        d = aneel.combine_first(d)
    return d.assign(valor=d["valor"].astype(float)), [pd.Period(m, freq="M") for m in p["bonus_itaipu"]]


def painel(ear, energia, band=None, bonus=()):
    """Painel mensal da energia elétrica no IPCA.

    Parameters
    ----------
    ear : pandas.Series
        EAR diária (%).
    energia : pandas.Series
        Variação mensal da energia elétrica no IPCA (%).
    band : pandas.DataFrame, optional
        Saída de `bandeiras`.
    bonus : sequence of pandas.Period
        Meses com bônus de Itaipu.

    Returns
    -------
    pandas.DataFrame
        ``y``, ``ear`` (fim do mês, %), ``dband`` (variação do adicional de
        bandeira, R$ por 100 kWh; zero antes de 2015 e sem bandeira
        conhecida), ``conhecida`` (bandeira digitada), ``bonus`` e ``mes``.
    """
    em = ear.groupby(ear.index.to_period("M")).last()
    v = band["valor"] if band is not None else pd.Series(dtype=float, index=pd.PeriodIndex([], freq="M"))
    idx = em.index.union(energia.index).union(v.index)
    idx = pd.period_range(idx.min(), idx.max() + 6, freq="M")
    nivel = v.reindex(idx)
    if len(v):
        nivel[idx < v.index[0]] = 0.0
    nivel = nivel.ffill().fillna(0.0)
    return pd.DataFrame({"y": energia.reindex(idx), "ear": em.reindex(idx), "dband": nivel.diff(), "conhecida": idx.isin(v.index),
                         "bonus": idx.isin(list(bonus)), "mes": idx.month}, index=idx)


def _ajustar(d, ate):
    dep = d["bonus"].shift(1, fill_value=False)
    tr = d[(d.index < ate) & ~d["bonus"] & ~dep].dropna(subset=["y", "dband"])
    X = pd.get_dummies(tr["mes"], prefix="m").astype(float)
    if tr["dband"].abs().sum() > 0:      # antes de 2015 não há bandeira
        X["dband"] = tr["dband"]
    return sm.OLS(tr["y"], X).fit()


def prever(d, t, r=None, dband=None):
    """Variação da energia elétrica no mês `t`, com os dados até `t` − 1.

    Média do mês do ano mais o efeito da mudança de bandeira (que a Aneel
    publica antes do mês). No mês depois de um bônus de Itaipu, devolve a queda.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel`.
    t : pandas.Period
        Mês.
    r : statsmodels results, optional
        Ajuste já feito.
    dband : float, optional
        Variação do adicional; padrão, a do painel.

    Returns
    -------
    float
        % no mês.
    """
    r = r or _ajustar(d, t)
    g = lambda q, b: float(r.params.get(f"m_{q.month}", 0.0) + r.params.get("dband", 0.0) * b)  # noqa: E731
    v = g(t, d.loc[t, "dband"] if dband is None else dband)
    if t - 1 in d.index and d.loc[t - 1, "bonus"] and np.isfinite(d.loc[t - 1, "y"]):
        v -= d.loc[t - 1, "y"] - g(t - 1, d.loc[t - 1, "dband"])
    return v


def avaliar(d):
    """Erro de 1 mês contra a média do mesmo mês, desde `INICIO_OOS`.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel`.

    Returns
    -------
    list
        RMSE do modelo, RMSE da média do mês, p de Diebold-Mariano e meses (p.p.).
    """
    from fpas import avaliacao as fav

    E, R = [], []
    for t in d.dropna(subset=["y"]).index:
        if t < pd.Period(INICIO_OOS, freq="M"):
            continue
        E.append(prever(d, t) - d.loc[t, "y"])
        R.append(float(d[(d.index < t) & (d["mes"] == t.month)]["y"].mean()) - d.loc[t, "y"])
    dm = fav.diebold_mariano(E, R)
    return [fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"], len(E)]


def projetar(d, n=3):
    """Energia elétrica no IPCA nos `n` meses depois do último divulgado.

    Depois da última bandeira digitada, ela fica parada.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel`.
    n : int, default 3
        Meses.

    Returns
    -------
    dict
        ``meses``, ``var`` (%), ``dband`` (R$ por 100 kWh), ``conhecida``
        (bandeira já publicada), ``dp`` (desvio do resíduo) e ``coef`` (p.p. por
        R$ 1 por 100 kWh).
    """
    ult = d["y"].dropna().index.max()
    r = _ajustar(d, ult + 1)
    meses = [ult + k for k in range(1, n + 1)]
    return {"meses": [str(t) for t in meses], "var": [prever(d, t, r) for t in meses], "dband": [float(d.loc[t, "dband"]) for t in meses],
            "conhecida": [bool(d.loc[t, "conhecida"]) for t in meses], "dp": float(np.sqrt(r.mse_resid)), "coef": float(r.params.get("dband", 0.0))}


def posicao(ear, anos=10):
    """EAR do último dia contra o mesmo dia do ano nos anos anteriores.

    Parameters
    ----------
    ear : pandas.Series
        EAR diária (%).
    anos : int, default 10
        Anos de comparação.

    Returns
    -------
    dict
        ``data``, ``ear``, ``media``, ``minimo``, ``maximo`` (%) e ``percentil`` (0 a 100).
    """
    d = ear.index.max()
    v = float(ear.iloc[-1])
    ant = [ear.get(d - pd.DateOffset(years=k)) for k in range(1, anos + 1)]
    ant = np.array([x for x in ant if x is not None and np.isfinite(x)], float)
    return {"data": f"{d:%Y-%m-%d}", "ear": v, "media": float(ant.mean()), "minimo": float(ant.min()), "maximo": float(ant.max()),
            "percentil": float(100 * (ant < v).mean())}

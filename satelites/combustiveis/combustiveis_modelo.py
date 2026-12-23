"""Modelo do satélite de combustíveis: do Brent em reais ao IPCA.

Para gasolina, óleo diesel e gás de botijão (itens do IPCA), regressão mensal
da variação do item na variação do Brent em reais (100·Δlog de Brent × PTAX)
no mês e nos três anteriores, estimada no regime de preços atual da Petrobras
(desde maio de 2023). A projeção usa o Brent observado e, adiante, o STEO da
EIA (`satelites.petroleo.petroleo_modelo`), com o câmbio parado na última
PTAX. A contribuição ao IPCA é o peso do item vezes a variação.

No mês em curso, a gasolina e o diesel saem do preço de produtor da ANP, que é
semanal e chega antes do IPCA. A defasagem compara esse preço, sem os tributos
federais e com a subvenção, com a paridade de importação da ANP (ADR 0068).
"""
from __future__ import annotations

import io
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import dados as fdados

ITENS = {"gasolina": 7657, "diesel": 7659, "glp": 7482}
"""Itens do IPCA (classificação 315 das tabelas 1419 e 7060)."""

ROTULOS = {"gasolina": "Gasolina", "diesel": "Óleo diesel", "glp": "Gás de botijão"}

INICIO_REGIME = "2023-05"
"""Início do regime de preços atual da Petrobras."""

INICIO_OOS = "2017-10"
"""Primeiro mês da avaliação fora da amostra."""

DEFASAGENS = 4
"""Meses do Brent na regressão (o corrente e os três anteriores)."""


URL_ANP = "https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/"
"""Pasta de preços da ANP."""

PRODUTOR = {"gasolina": "Gasolina A Comum (R$/litro)", "diesel": "Óleo Diesel S-10 (R$/litro)"}
"""Produtos na planilha de preços de produtores e importadores da ANP (semanal, com
PIS/Cofins e Cide, sem ICMS)."""

PARIDADE = {"gasolina": "Gasolina R$ semanal", "diesel": "Diesel R$ semanal"}
"""Abas da planilha de paridade de importação da ANP (S&P Global, sem tributos)."""

PORTOS = ["Itaqui", "Suape", "Aratu", "Santos", "Paranagua"]
"""Portos com paridade desde nov/2018; a defasagem usa a média deles."""

PREMISSAS = Path(__file__).resolve().parent / "premissas.toml"
"""Tributos federais e subvenções por litro."""


def _planilha_produtor(b, produto):
    d = pd.read_excel(io.BytesIO(b), header=None, skiprows=9, engine="calamine")
    d = d[d[0] == produto]
    return pd.Series(pd.to_numeric(d[8], errors="coerce").values, index=pd.to_datetime(d[1])).dropna().sort_index()


def _planilha_paridade(b, aba):
    d = pd.read_excel(io.BytesIO(b), sheet_name=aba, header=None, engine="calamine")
    cab = [str(c).strip() for c in d.iloc[2]]
    col = [cab.index(p) for p in PORTOS]
    d = d.iloc[3:]
    s = pd.Series(d[col].apply(pd.to_numeric, errors="coerce").mean(axis=1).values,
                  index=pd.to_datetime(d[1].astype(str).str[:10], dayfirst=True, errors="coerce"))
    return s[s.index.notna()].dropna().sort_index()


def coleta_anp():
    """Preço de produtor e paridade de importação, semanais, com cópia local.

    Returns
    -------
    dict
        ``produtor`` e ``paridade`` (por produto, R$/litro, índice no início da
        semana) e ``fontes``.
    """
    memo = {}

    def arq(nome):
        if nome not in memo:
            try:
                memo[nome] = fdados.baixar(URL_ANP + nome, tentativas=2, timeout=60, navegador=True)
            except Exception as e:  # noqa: BLE001 — a falha vale para os dois produtos do arquivo
                memo[nome] = e
        if isinstance(memo[nome], Exception):
            raise memo[nome]
        return memo[nome]
    out = {"produtor": {}, "paridade": {}, "fontes": {}}
    for k in PRODUTOR:
        out["produtor"][k], out["fontes"][f"Preço de produtor, {k}"] = fdados.com_copia(
            f"anp_produtor_{k}", lambda k=k: _planilha_produtor(arq("ppidp/precos-medios-ponderados-semanais-2013.xls"), PRODUTOR[k]),
            "ANP, preços médios ponderados de produtores e importadores")
        out["paridade"][k], out["fontes"][f"Paridade, {k}"] = fdados.com_copia(
            f"anp_ppi_{k}", lambda k=k: _planilha_paridade(arq("arq-ppi/ppi.xlsx"), PARIDADE[k]), "ANP, preços de paridade de importação")
    return out


def liquido(produto, semanas, caminho=PREMISSAS):
    """Tributo federal menos subvenção no preço de produtor, por semana.

    Parameters
    ----------
    produto : str
        ``"gasolina"`` ou ``"diesel"``.
    semanas : pandas.DatetimeIndex
        Início das semanas.
    caminho : pathlib.Path
        Arquivo de premissas.

    Returns
    -------
    pandas.Series
        R$/litro; ``NaN`` antes da primeira faixa digitada.
    """
    f = tomllib.loads(Path(caminho).read_text(encoding="utf-8"))[produto]
    s = pd.Series(np.nan, index=semanas)
    for x in f:
        s[semanas >= pd.Timestamp(x["desde"]) - pd.Timedelta(days=3)] = float(x["liquido"])
    return s


def defasagem(produtor, paridade, liq):
    """Preço de produtor contra a paridade de importação, semanal.

    Parameters
    ----------
    produtor, paridade : pandas.Series
        R$/litro, semanais.
    liq : pandas.Series
        Saída de `liquido`.

    Returns
    -------
    pandas.DataFrame
        ``produtor`` (da ANP), ``recebido`` (sem tributo e com a subvenção),
        ``paridade``, ``rs`` (R$/litro) e ``pct`` (%): negativo, o produtor
        recebe menos que a paridade.
    """
    j = lambda s: s.groupby(s.index.to_period("W")).last()  # noqa: E731
    d = pd.DataFrame({"produtor": j(produtor), "liq": j(liq), "paridade": j(paridade)}).dropna()
    d["recebido"] = d["produtor"] - d["liq"]
    d["rs"] = d["recebido"] - d["paridade"]
    d["pct"] = 100 * d["rs"] / d["paridade"]
    return d.drop(columns="liq")


def painel_produtor(y, produtor):
    """Variação do item no IPCA e do preço de produtor no mês.

    Parameters
    ----------
    y : pandas.Series
        Item do IPCA, % ao mês.
    produtor : pandas.Series
        Preço de produtor semanal, R$/litro.

    Returns
    -------
    pandas.DataFrame
        ``y``; ``dp`` (variação da média do mês, 100·Δlog); ``fim`` (última
        semana do mês anterior contra a média dele, 100·log): o que já estava
        contratado no começo do mês; e ``semanas``.
    """
    g = produtor.groupby(produtor.index.to_period("M"))
    lm = 100 * np.log(g.mean())
    d = pd.DataFrame({"dp": lm.diff(), "fim": (100 * np.log(g.last()) - lm).shift(1), "semanas": g.count()})
    return d.join(y.rename("y"), how="outer")


def ajustar_produtor(d, ate, cols=("dp", "fim")):
    """Regressão do item no preço de produtor, com os meses antes de `ate`.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel_produtor`.
    ate : pandas.Period
        Primeiro mês fora da estimação.
    cols : sequence of str
        Explicativas; só ``fim`` para a previsão antes de o mês começar.

    Returns
    -------
    numpy.ndarray
        Constante e coeficientes.
    """
    t = d[(d.index < ate) & (d.index >= pd.Period("2016-10", freq="M"))].dropna(subset=["y", *cols])
    X = np.column_stack([np.ones(len(t))] + [t[c] for c in cols])
    return np.linalg.lstsq(X, t["y"].to_numpy(float), rcond=None)[0]


def mes_em_curso(d, minimo=1):
    """Item do IPCA no mês seguinte ao último divulgado, pelo preço de produtor.

    Parameters
    ----------
    d : pandas.DataFrame
        Saída de `painel_produtor`.
    minimo : int
        Semanas necessárias no mês.

    Returns
    -------
    tuple or None
        Mês, variação (%) e semanas usadas; ``None`` com menos de `minimo`
        semanas.
    """
    m = d["y"].dropna().index.max() + 1
    if m not in d.index or not d.loc[m, "semanas"] >= minimo:
        return None
    return m, float(ajustar_produtor(d, m) @ [1.0, d.loc[m, "dp"], d.loc[m, "fim"]]), int(d.loc[m, "semanas"])


def coleta():
    """IPCA dos itens, Brent diário, PTAX e STEO, com cópia local.

    Returns
    -------
    dict
        ``var`` e ``peso`` (DataFrame mensal por item, % ao mês e % do IPCA),
        ``brent`` (diário, US$/barril), ``ptax`` (diária, R$/US$), ``steo``
        (mensal, US$/barril), ``steo_data`` e ``fontes``.
    """
    from qpm import dados as qd
    from satelites.petroleo import petroleo_modelo as pm

    fontes = {}
    tabs = {}
    for v, nome in ((63, "var"), (66, "peso")):
        fr = []
        for t in (1419, 7060):
            x, fontes[f"IPCA {t} v{v}"] = fdados.tabela_sidra(f"ipca_combustiveis_{t}_{v}", t, v, 315, list(ITENS.values()))
            fr.append(x)
        x = pd.concat(fr)
        x["item"] = x["categoria"].astype(int).map({c: k for k, c in ITENS.items()})
        p = x.pivot_table(index="periodo", columns="item", values="valor")
        p.index = pd.PeriodIndex([f"{str(s)[:4]}-{str(s)[4:6]}" for s in p.index], freq="M")
        tabs[nome] = p.sort_index()
    br, fontes["Brent"] = qd.brent_diario(com_fonte=True)
    px, fontes["PTAX"] = fdados.serie_sgs(1, "01/01/2007")
    st, data, fontes["STEO"] = pm.steo()
    return {"var": tabs["var"], "peso": tabs["peso"], "brent": br, "ptax": pd.Series(px.values, index=pd.DatetimeIndex(px.index)),
            "steo": st, "steo_data": data, "fontes": fontes}


def petroleo_reais(brent, ptax, steo, ate):
    """Brent em reais, mensal, com o STEO e o câmbio parado depois do observado.

    Parameters
    ----------
    brent, ptax : pandas.Series
        Diárias.
    steo : pandas.Series
        Mensal (US$/barril).
    ate : pandas.Period
        Último mês.

    Returns
    -------
    tuple of pandas.Series
        Variação mensal (100·Δlog, %) e marcação ``True`` nos meses
        observados por completo.
    """
    bm = brent.groupby(brent.index.to_period("M")).mean()
    pm_ = ptax.groupby(ptax.index.to_period("M")).mean()
    ult = brent.index.max()
    meses = pd.period_range(bm.index.min(), ate, freq="M")
    usd, obs = [], []
    for m in meses:
        completo = m.end_time.normalize() <= ult.normalize() + pd.Timedelta(days=3) and m in bm.index
        usd.append(float(bm[m]) if completo else float(steo.get(m, bm.iloc[-1])))
        obs.append(bool(completo))
    usd = pd.Series(usd, index=meses)
    fx = pm_.reindex(meses).ffill().fillna(float(ptax.iloc[-1]))
    fx[~pd.Series(obs, index=meses)] = float(ptax.iloc[-1])
    return (100 * np.log(usd * fx)).diff(), pd.Series(obs, index=meses)


def _X(oil, idx):
    return pd.DataFrame({f"o{k}": oil.shift(k) for k in range(DEFASAGENS)}).reindex(idx)


def ajustar(var, oil, item, ini=INICIO_REGIME, ate=None):
    """Regressão do item no Brent em reais.

    Parameters
    ----------
    var : pandas.DataFrame
        Variação mensal dos itens (%).
    oil : pandas.Series
        Variação mensal do Brent em reais (%).
    item : str
        Chave de `ITENS`.
    ini : str
        Primeiro mês.
    ate : pandas.Period, optional
        Último mês.

    Returns
    -------
    statsmodels results
    """
    y = var[item].loc[ini:ate].dropna()
    d = pd.concat([y.rename("y"), _X(oil, y.index)], axis=1).dropna()
    return sm.OLS(d["y"], sm.add_constant(d.drop(columns="y"))).fit()


def projetar(var, peso, oil, fim):
    """Variação e contribuição ao IPCA de cada item nos meses depois do último IPCA.

    Parameters
    ----------
    var, peso : pandas.DataFrame
        Variação (%) e peso (% do IPCA) mensais dos itens.
    oil : pandas.Series
        Saída de `petroleo_reais` (até `fim`).
    fim : pandas.Period
        Último mês projetado.

    Returns
    -------
    dict
        ``meses``; por item: ``var`` (% ao mês), ``contrib`` (p.p. do IPCA),
        ``repasse`` (soma dos coeficientes) e ``dp`` (desvio do resíduo).
    """
    ult = var.dropna(how="all").index.max()
    meses = pd.period_range(ult + 1, fim, freq="M")
    out = {"meses": [str(m) for m in meses]}
    for k in ITENS:
        r = ajustar(var, oil, k)
        X = sm.add_constant(_X(oil, meses), has_constant="add")
        v = X @ r.params
        w = float(peso[k].dropna().iloc[-1])
        out[k] = {"var": v.tolist(), "contrib": (w / 100 * v).tolist(), "repasse": float(r.params.drop("const").sum()),
                  "dp": float(np.sqrt(r.mse_resid)), "peso": w}
    return out


def avaliar_produtor(y, produtor, oil, var, item):
    """Erro no mês em curso: preço de produtor contra o Brent, desde `INICIO_OOS`.

    Parameters
    ----------
    y : pandas.Series
        Item do IPCA, % ao mês.
    produtor : pandas.Series
        Preço de produtor semanal.
    oil : pandas.Series
        Variação mensal do Brent em reais (%), observada.
    var : pandas.DataFrame
        Variação mensal dos itens (para `ajustar`).
    item : str
        ``"gasolina"`` ou ``"diesel"``.

    Returns
    -------
    list
        Rótulo, RMSE com o preço de produtor, RMSE com o Brent, p de
        Diebold-Mariano e meses (p.p.).
    """
    from fpas import avaliacao as fav

    d = painel_produtor(y, produtor)
    A, B = [], []
    for t in d.loc[INICIO_OOS:].dropna().index:
        x = _X(oil, pd.PeriodIndex([t], freq="M"))
        if x.isna().any().any():
            continue
        r = ajustar(var, oil, item, "2016-10", t - 1)
        B.append(float(r.params["const"] + (r.params.drop("const") * x.iloc[0]).sum()) - y[t])
        A.append(float(ajustar_produtor(d, t) @ [1.0, d.loc[t, "dp"], d.loc[t, "fim"]]) - y[t])
    dm = fav.diebold_mariano(A, B)
    return [ROTULOS[item], fav.metricas(A)["rmse"], fav.metricas(B)["rmse"], None if dm is None else dm["p"], len(A)]


def acumulado(var_hist, proj, item, ano):
    """Variação do item no ano (dezembro sobre dezembro), com o realizado e a projeção.

    Parameters
    ----------
    var_hist : pandas.DataFrame
        Variação mensal realizada.
    proj : dict
        Saída de `projetar`.
    item : str
        Chave de `ITENS`.
    ano : int
        Ano.

    Returns
    -------
    float or None
        %; ``None`` se faltar algum mês.
    """
    s = var_hist[item].dropna().copy()
    for m, v in zip(proj["meses"], proj[item]["var"]):
        s[pd.Period(m, freq="M")] = v
    a = s[s.index.year == ano]
    return float((np.prod(1 + a / 100) - 1) * 100) if len(a) == 12 else None


def avaliar(var, oil):
    """Erro de 1 mês com o Brent conhecido, contra a média, desde `INICIO_OOS`.

    A regressão usa os meses desde outubro de 2016 (paridade de importação e
    regime atual) até o mês anterior; a referência é a média do mesmo período.

    Parameters
    ----------
    var : pandas.DataFrame
        Variação mensal dos itens (%).
    oil : pandas.Series
        Variação mensal do Brent em reais (%), observada.

    Returns
    -------
    list of list
        Por item: rótulo, RMSE do modelo, RMSE da média, p de Diebold-Mariano, meses (p.p.).
    """
    from fpas import avaliacao as fav

    lin = []
    for k in ITENS:
        E, R = [], []
        for t in var[k].loc[INICIO_OOS:].dropna().index:
            r = ajustar(var, oil, k, "2016-10", t - 1)
            x = _X(oil, pd.PeriodIndex([t], freq="M"))
            if x.isna().any().any():
                continue
            p = float(r.params["const"] + (r.params.drop("const") * x.iloc[0]).sum())
            mu = float(var[k].loc["2016-10":t - 1].mean())
            E.append(p - var[k][t])
            R.append(mu - var[k][t])
        dm = fav.diebold_mariano(E, R)
        lin.append([ROTULOS[k], fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"], len(E)])
    return lin

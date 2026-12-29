"""Modelo do satélite Copom: probit ordenado do ritmo das decisões de juros.

Cada reunião do Copom desde 2006 é uma observação. O que se modela é a
**mudança de ritmo**: a decisão (variação da meta Selic, p.p.) menos a
decisão da reunião anterior, em cinco categorias ordenadas (−0,50 ou menos,
−0,25, 0, +0,25, +0,50 ou mais). Repetir a última decisão é a referência
difícil de bater uma reunião à frente; o probit diz quando o Copom acelera,
desacelera ou inverte. A probabilidade de cada categoria depende do que o
Copom sabia antes da reunião:

- ``exp_gap``: expectativa Focus para o IPCA 12 meses à frente menos a meta (p.p.);
- ``juro_real``: meta Selic menos a expectativa Focus 12 meses (p.p.);
- ``ativ``: crescimento do IBC-Br dessazonalizado em 12 meses, média de 3 meses (%);
- ``dprev``: decisão da reunião anterior (p.p.).

A especificação saiu da comparação fora da amostra (2014–2026) com o IPCA
divulgado e o câmbio, que não melhoraram a previsão.

Os dados usam só o que estava divulgado antes da reunião (defasagens de
publicação de 40 dias para o IPCA, 75 para o IBC-Br e 15 para a PTAX). O
calendário das reuniões sai do próprio Focus: a última data de coleta da
expectativa de cada reunião é o dia da reunião.

A projeção das próximas reuniões simula a cadeia de decisões (cada uma muda o
juro real e a decisão anterior da seguinte), com as demais variáveis
constantes (modo independente) ou tiradas da projeção da casa (modo
condicionado). Só dados públicos (BCB SGS e Focus).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as D

CATEGORIAS = [-0.5, -0.25, 0.0, 0.25, 0.5]
"""Mudança de ritmo representativa de cada categoria (decisão menos a anterior), p.p.; as pontas agregam ±0,50 p.p. ou mais."""

REGRESSORES = ["exp_gap", "juro_real", "ativ", "dprev"]
"""Variáveis explicativas do probit, na ordem do vetor de coeficientes."""

EXOGENOS = ["exp_gap", "ativ"]
"""Regressores que não dependem das decisões simuladas (constantes ou tirados da casa na projeção)."""

INICIO = "2006-01-01"
"""Primeira reunião da amostra (oito reuniões por ano desde 2006)."""

FOLGA_INICIO = 120
"""Dias depois de `INICIO` em que a amostra ainda pode começar."""

INICIO_OOS = "2014-01-01"
"""Primeira reunião da avaliação pseudo-fora da amostra (janela expansiva)."""

DEFASAGEM = {"ipca": 40, "ibc": 75, "ptax": 15}
"""Dias entre o fim do mês de referência e a reunião para que o dado conte como divulgado."""

ESPACO = 45.5
"""Dias entre reuniões futuras, quando o calendário não é conhecido."""

FONTES = {"meta Selic": 432, "IPCA 12 meses": 13522, "meta de inflação": 13521,
          "IBC-Br dessazonalizado": 24364, "PTAX média mensal": 3698}
"""Séries do SGS usadas pelo satélite."""


# --------------------------------------------------------------------- dados
def coleta():
    """Baixa as séries do satélite (com cópia local, `fpas.dados`).

    Returns
    -------
    dict
        ``focus_selic`` (DataFrame ``Data, Reuniao, Mediana``: expectativa da
        meta Selic por reunião), ``focus12`` (Series diária, IPCA 12 meses à
        frente, mediana suavizada, %), ``meta`` (Series diária, meta Selic,
        % a.a.), ``ipca12`` (mensal, %), ``meta_inf`` (anual, %), ``ibc``
        (mensal, índice dessazonalizado), ``ptax`` (mensal, R$/US$) e
        ``fontes``.
    """
    fontes = {}
    fs = D.olinda("ExpectativasMercadoSelic", "baseCalculo eq 0", "Data,Reuniao,Mediana", top=400000)
    fs["Data"] = pd.to_datetime(fs["Data"])
    f12 = D.olinda("ExpectativasMercadoInflacao12Meses", "Indicador eq 'IPCA' and Suavizada eq 'S' and baseCalculo eq 0", "Data,Mediana")
    f12 = f12.assign(Data=pd.to_datetime(f12["Data"])).groupby("Data")["Mediana"].mean().sort_index()
    fontes["Focus"] = "BCB Focus (Olinda): Selic por reunião e IPCA 12 meses"
    meta, fontes["meta Selic"] = D.com_copia("sgs_432", lambda: D.sgs_janelas(432, "2004-01-01"), "BCB SGS 432")
    out = {"focus_selic": fs, "focus12": f12, "meta": meta.sort_index()}
    for k, c in [("ipca12", 13522), ("meta_inf", 13521), ("ibc", 24364), ("ptax", 3698)]:
        out[k], fontes[k] = D.serie_sgs(c, "01/01/2003")
    out["fontes"] = fontes
    return out


def _ultimo(s: pd.Series, d):
    """Último valor de `s` com índice até a data `d` (ou NaN)."""
    s = s.loc[:d]
    return float(s.iloc[-1]) if len(s) else np.nan


def _meta_inflacao(meta_inf: pd.Series, d):
    """Meta de inflação relevante na data `d`: a do ano seguinte a partir de julho."""
    ano = d.year + (1 if d.month >= 7 else 0)
    m = meta_inf.copy(); m.index = pd.DatetimeIndex(m.index).year
    return float(m.loc[:ano].iloc[-1])


def reunioes(dados: dict):
    """Calendário das reuniões já realizadas e decisões.

    A data de cada reunião é a última data de coleta do Focus para ela; a
    decisão é a meta oito dias depois menos a meta na data da reunião.

    Parameters
    ----------
    dados : dict
        Saída de `coleta`.

    Returns
    -------
    realizadas : pandas.DataFrame
        Uma linha por reunião desde `INICIO`: ``reuniao``, ``data``,
        ``meta_antes``, ``meta_depois``, ``delta`` (p.p.) e ``focus`` (mediana
        do Focus para a decisão na véspera, p.p.).
    futuras : list of str
        Rótulos das reuniões ainda não realizadas (``"R1/2027"``), em ordem.
    """
    fs, meta = dados["focus_selic"], dados["meta"]
    hoje = fs["Data"].max()
    ult = fs.groupby("Reuniao")["Data"].max()
    ordem = lambda r: (int(r.split("/")[1]), int(r[1:].split("/")[0]))
    feitas = sorted([r for r, d in ult.items() if d < hoje], key=ordem)
    futuras = sorted([r for r, d in ult.items() if d >= hoje], key=ordem)
    linhas = []
    for r in feitas:
        d = ult[r]
        if d < pd.Timestamp(INICIO):
            continue
        antes, depois = _ultimo(meta, d), _ultimo(meta, d + pd.Timedelta(days=8))
        f = fs[(fs["Reuniao"] == r) & (fs["Data"] < d)]
        foc = float(f.loc[f["Data"].idxmax(), "Mediana"]) - antes if len(f) else np.nan
        linhas.append({"reuniao": r, "data": d, "meta_antes": antes, "meta_depois": depois,
                       "delta": round(depois - antes, 2), "focus": round(foc, 2)})
    return pd.DataFrame(linhas), futuras


def regressores(dados: dict, datas, dprev):
    """Regressores do probit nas datas das reuniões, em tempo real.

    Parameters
    ----------
    dados : dict
        Saída de `coleta`.
    datas : sequence of pandas.Timestamp
        Datas das reuniões.
    dprev : sequence of float
        Decisão da reunião anterior a cada uma, p.p.

    Returns
    -------
    pandas.DataFrame
        Uma linha por reunião, com `REGRESSORES` e, para referência,
        ``infl_gap`` (IPCA 12 meses divulgado menos a meta, p.p.) e ``cambio``
        (variação da PTAX em 3 meses, %).
    """
    ibc = dados["ibc"].sort_index()
    ibc_g = (ibc.rolling(3).mean() / ibc.rolling(3).mean().shift(12) - 1) * 100
    ptax = dados["ptax"].sort_index()
    ptax_g = (ptax / ptax.shift(3) - 1) * 100
    rows = []
    for d, dp in zip(datas, dprev):
        d = pd.Timestamp(d)
        mi = _meta_inflacao(dados["meta_inf"], d)
        f12 = _ultimo(dados["focus12"], d - pd.Timedelta(days=1))
        # mês de referência + fim do mês: dado divulgado até d − defasagem
        ref = lambda s, k: _ultimo(s, d - pd.Timedelta(days=DEFASAGEM[k] + 30))
        rows.append({"exp_gap": f12 - mi, "infl_gap": ref(dados["ipca12"], "ipca") - mi,
                     "ativ": ref(ibc_g, "ibc"), "cambio": ref(ptax_g, "ptax"),
                     "juro_real": _ultimo(dados["meta"], d) - f12, "dprev": dp})
    return pd.DataFrame(rows)


def categoria(ritmo):
    """Índice da categoria (0 a 4) de uma mudança de ritmo, p.p.

    Parameters
    ----------
    ritmo : float or array_like
        Decisão menos a decisão anterior, p.p.

    Returns
    -------
    numpy.ndarray
        Índices em `CATEGORIAS`, com as pontas agregando ±0,50 p.p. ou mais.
    """
    d = np.clip(np.round(np.asarray(ritmo, float) / 0.25) * 0.25, CATEGORIAS[0], CATEGORIAS[-1])
    return np.searchsorted(CATEGORIAS, d)


def base(dados: dict):
    """Amostra de estimação: reuniões realizadas com regressores e categoria.

    Parameters
    ----------
    dados : dict
        Saída de `coleta`.

    Returns
    -------
    amostra : pandas.DataFrame
        Saída de `reunioes` mais os regressores, ``ritmo`` (decisão menos a
        anterior, p.p.) e ``cat`` (índice da categoria), sem linhas
        incompletas.
    futuras : list of str
        Rótulos das próximas reuniões.

    Raises
    ------
    fpas.dados.SerieIncompleta
        Se a amostra não começa perto de `INICIO`: alguma série veio sem o
        começo, e o probit sairia de uma amostra menor sem aviso.
    """
    r, futuras = reunioes(dados)
    r["dprev"] = r["delta"].shift(1).fillna(0.0)
    X = regressores(dados, r["data"], r["dprev"])
    am = pd.concat([r.reset_index(drop=True), X.drop(columns="dprev")], axis=1)
    am["ritmo"] = am["delta"] - am["dprev"]
    am["cat"] = categoria(am["ritmo"])
    am = am.dropna(subset=REGRESSORES).reset_index(drop=True)
    limite = pd.Timestamp(INICIO) + pd.Timedelta(days=FOLGA_INICIO)
    if am.empty or am["data"].iloc[0] > limite:
        comeco = {"Focus Selic": dados["focus_selic"]["Data"].min(), **{k: dados[k].index.min() for k in ("focus12", "meta", "meta_inf", "ibc")}}
        raise D.SerieIncompleta("Copom: a amostra não começa em " + INICIO[:4] + "; início de cada série: "
                                + ", ".join(f"{k} {v:%d/%m/%Y}" for k, v in comeco.items()))
    return am, futuras


# ---------------------------------------------------------------- estimação
class Probit:
    """Probit ordenado da mudança de ritmo das decisões do Copom.

    Parameters
    ----------
    amostra : pandas.DataFrame
        Saída de `base` (ou um recorte dela).

    Attributes
    ----------
    beta : numpy.ndarray
        Coeficientes dos `REGRESSORES`.
    cortes : numpy.ndarray
        Os limiares entre categorias, crescentes.
    media, desvio : numpy.ndarray
        Padronização dos regressores (média e desvio da amostra).
    """

    def __init__(self, amostra: pd.DataFrame):
        from statsmodels.miscmodels.ordinal_model import OrderedModel
        X = amostra[REGRESSORES].to_numpy(float)
        self.media, self.desvio = X.mean(0), X.std(0) + 1e-9
        y = pd.Series(pd.Categorical(amostra["cat"], categories=range(len(CATEGORIAS)), ordered=True))
        mod = OrderedModel(y, (X - self.media) / self.desvio, distr="probit")
        res = mod.fit(method="bfgs", disp=False, maxiter=2000)
        k = len(REGRESSORES)
        self.beta = np.asarray(res.params[:k])
        self.cortes = np.asarray(mod.transform_threshold_params(res.params)[1:-1])
        self.res = res

    def probabilidades(self, X):
        """Probabilidade de cada categoria.

        Parameters
        ----------
        X : array_like
            Regressores, n × len(`REGRESSORES`), nas unidades originais.

        Returns
        -------
        numpy.ndarray
            n × len(`CATEGORIAS`), linhas somando 1.
        """
        from scipy.stats import norm
        X = np.atleast_2d(np.asarray(X, float))
        z = ((X - self.media) / self.desvio) @ self.beta
        F = norm.cdf(self.cortes[None, :] - z[:, None])
        F = np.hstack([np.zeros((len(z), 1)), F, np.ones((len(z), 1))])
        return np.diff(F, axis=1)

    def coeficientes(self):
        """Coeficientes padronizados e estatísticas z.

        Returns
        -------
        list of list
            ``[regressor, coeficiente, z]`` por regressor.
        """
        z = np.asarray(self.res.tvalues[:len(REGRESSORES)])
        return [[r, round(float(b), 3), round(float(t), 2)] for r, b, t in zip(REGRESSORES, self.beta, z)]


# ---------------------------------------------------------------- avaliação
def avaliar(amostra: pd.DataFrame, inicio=INICIO_OOS):
    """Avaliação pseudo-fora da amostra, uma reunião à frente.

    Reestima o probit com as reuniões anteriores a cada reunião desde
    `inicio` e compara a decisão esperada com a realizada.

    Parameters
    ----------
    amostra : pandas.DataFrame
        Saída de `base`.
    inicio : str, default `INICIO_OOS`
        Primeira reunião avaliada.

    Returns
    -------
    pandas.DataFrame
        Uma linha por reunião avaliada: ``reuniao``, ``data``, ``delta``,
        ``esperado`` (decisão anterior + mudança de ritmo esperada, p.p.),
        ``modal`` (decisão anterior + mudança mais provável, p.p.), ``prob_modal``, ``focus``
        (mediana do Focus na véspera), ``repete`` (decisão anterior) e
        ``manutencao`` (zero).
    """
    out = []
    cat = np.array(CATEGORIAS)
    for i in amostra.index[amostra["data"] >= pd.Timestamp(inicio)]:
        m = Probit(amostra.loc[: i - 1])
        p = m.probabilidades(amostra.loc[[i], REGRESSORES])[0]
        l = amostra.loc[i]
        out.append({"reuniao": l["reuniao"], "data": l["data"], "delta": l["delta"], "esperado": float(l["dprev"] + p @ cat),
                    "modal": float(l["dprev"] + cat[p.argmax()]), "prob_modal": float(p.max()), "focus": l["focus"],
                    "repete": l["dprev"], "manutencao": 0.0})
    return pd.DataFrame(out)


def metricas_oos(oos: pd.DataFrame):
    """Erro e acerto de cada previsão na avaliação pseudo-fora da amostra.

    Parameters
    ----------
    oos : pandas.DataFrame
        Saída de `avaliar`.

    Returns
    -------
    dict
        Por previsão (``probit``, ``probit_modal``, ``repete``, ``manutencao``,
        ``focus``): ``rmse`` (p.p.), ``acerto`` (fração de reuniões em que a
        previsão arredondada a 0,25 p.p. acertou a decisão) e ``n``.
    """
    cols = {"probit": "esperado", "probit_modal": "modal", "repete": "repete", "manutencao": "manutencao", "focus": "focus"}
    out = {}
    for nome, c in cols.items():
        ok = oos[[c, "delta"]].dropna()
        e = ok[c] - ok["delta"]
        acerto = (np.round(ok[c] / 0.25) * 0.25 == np.round(ok["delta"] / 0.25) * 0.25).mean()
        out[nome] = {"rmse": round(float(np.sqrt((e**2).mean())), 3), "acerto": round(float(acerto), 3), "n": int(len(ok))}
    return out


# ---------------------------------------------------------------- projeção
def datas_futuras(ultima, n, calendario=None):
    """Datas das próximas reuniões.

    Parameters
    ----------
    ultima : pandas.Timestamp
        Data da última reunião realizada.
    n : int
        Número de reuniões.
    calendario : list, optional
        Datas conhecidas; se faltarem, o resto é espaçado de `ESPACO` dias.

    Returns
    -------
    list of pandas.Timestamp
    """
    cal = [pd.Timestamp(d) for d in (calendario or [])][:n]
    d = cal[-1] if cal else pd.Timestamp(ultima)
    while len(cal) < n:
        d = d + pd.Timedelta(days=ESPACO)
        cal.append(d.normalize())
    return cal


def simular(modelo: Probit, x0: dict, meta0: float, f12, n=8, sims=4000, semente=0, cenario=None):
    """Simula a cadeia de decisões nas próximas reuniões.

    Cada mudança de ritmo é sorteada das probabilidades do probit; a decisão
    (anterior + mudança) muda a meta, o juro real (meta − expectativa) e a
    decisão anterior da reunião seguinte.

    Parameters
    ----------
    modelo : Probit
        Modelo estimado.
    x0 : dict
        Regressores da primeira reunião futura (`REGRESSORES`), com ``dprev``
        igual à última decisão.
    meta0 : float
        Meta Selic vigente, % a.a.
    f12 : float or sequence
        Expectativa de inflação 12 meses (%) em cada reunião (constante, ou
        uma por reunião no modo condicionado).
    n : int, default 8
        Número de reuniões.
    sims : int, default 4000
        Número de trajetórias simuladas.
    semente : int, default 0
        Semente do sorteio.
    cenario : list of dict, optional
        `EXOGENOS` por reunião (modo condicionado); sem ele, ficam iguais aos
        de `x0`.

    Returns
    -------
    dict
        ``metas`` (sims × n, meta depois de cada reunião, % a.a.),
        ``decisoes`` (sims × n, p.p.), ``prob_primeira`` (probabilidade de
        cada decisão possível na próxima reunião, ``{decisão: prob}``),
        ``modal`` (trajetória da mudança mais provável a cada passo, com a
        decisão, a meta resultante e a probabilidade) e ``esperado`` (decisão
        média por reunião, p.p.).
    """
    rng = np.random.default_rng(semente)
    cat = np.array(CATEGORIAS)
    f12 = np.broadcast_to(np.asarray(f12, float), (n,))
    metas = np.zeros((sims, n)); decs = np.zeros((sims, n))
    meta = np.full(sims, float(meta0)); dprev = np.full(sims, float(x0["dprev"]))
    prob1 = None

    def matriz(k, meta, dprev):
        ex = dict(x0, **(cenario[k] if cenario else {}))
        cols = {"juro_real": meta - f12[k], "dprev": dprev}
        return np.column_stack([cols[r] if r in cols else np.full(len(meta), ex[r]) for r in REGRESSORES])

    for k in range(n):
        P = modelo.probabilidades(matriz(k, meta, dprev))
        if k == 0:
            prob1 = {round(float(x0["dprev"] + c), 2): float(p) for c, p in zip(cat, P[0])}
        j = (rng.random(sims)[:, None] > np.cumsum(P, axis=1)).sum(1)
        d = dprev + cat[np.minimum(j, len(cat) - 1)]
        meta = meta + d; dprev = d
        metas[:, k] = meta; decs[:, k] = d
    modal, m, dp = [], float(meta0), float(x0["dprev"])
    for k in range(n):
        p = modelo.probabilidades(matriz(k, np.array([m]), np.array([dp])))[0]
        dp = dp + float(cat[p.argmax()]); m += dp
        modal.append({"decisao": round(dp, 2), "meta": round(m, 2), "prob": float(p.max())})
    return {"metas": metas, "decisoes": decs, "prob_primeira": prob1, "modal": modal, "esperado": decs.mean(0)}


def media_trimestral(datas, metas, meta_hist: pd.Series, trimestres, spread=0.11):
    """Selic efetiva média de cada trimestre: meta observada e meta simulada.

    Até a última data de `meta_hist`, vale a meta observada; depois, a meta
    vigente até a primeira reunião futura e, a partir do dia seguinte a cada
    reunião, a decidida nela. A Selic efetiva é a meta menos `spread`
    (diferença média entre meta e efetiva, `blocos.mercado.SPREAD_META`).

    Parameters
    ----------
    datas : list of pandas.Timestamp
        Datas das reuniões futuras.
    metas : numpy.ndarray
        sims × n, meta depois de cada reunião (% a.a.), ou um vetor n.
    meta_hist : pandas.Series
        Meta Selic diária observada, % a.a.
    trimestres : list of str
        Trimestres (``"2027Q1"``) a calcular.
    spread : float, default 0.11
        Meta menos Selic efetiva, p.p.

    Returns
    -------
    numpy.ndarray
        sims × len(trimestres), Selic efetiva média, % a.a.
    """
    metas = np.atleast_2d(metas)
    sims = metas.shape[0]
    hist = meta_hist.sort_index()
    ult = hist.index[-1]
    meta0 = float(hist.iloc[-1])
    efetivas = np.array([pd.Timestamp(d) + pd.Timedelta(days=1) for d in datas], dtype="datetime64[ns]")
    cols = np.column_stack([np.full(sims, meta0), metas])
    out = np.zeros((sims, len(trimestres)))
    for j, q in enumerate(trimestres):
        p = pd.Period(q, freq="Q")
        dias = pd.date_range(p.start_time, p.end_time.normalize(), freq="D")
        obs = hist.reindex(hist.index.union(dias)).ffill().reindex(dias[dias <= ult])
        fut = dias[dias > ult]
        idx = np.searchsorted(efetivas, fut.values, side="right")
        soma = obs.sum() + (cols[:, idx].sum(1) if len(fut) else 0)
        out[:, j] = soma / len(dias) - spread
    return out


def avaliar_trajetoria(amostra: pd.DataFrame, dados: dict, h=4, inicio=INICIO_OOS, sims=1000):
    """Avaliação pseudo-fora da amostra da meta Selic até `h` reuniões à frente.

    Em cada reunião de origem (desde `inicio`), com o probit estimado até
    ela, simula as `h` reuniões seguintes com os regressores da origem
    (modo independente) e compara a meta média simulada com a realizada.

    Parameters
    ----------
    amostra : pandas.DataFrame
        Saída de `base`.
    dados : dict
        Saída de `coleta` (para o Focus por reunião).
    h : int, default 4
        Número de reuniões à frente.
    inicio : str, default `INICIO_OOS`
        Primeira reunião de origem.
    sims : int, default 1000
        Trajetórias simuladas por origem.

    Returns
    -------
    pandas.DataFrame
        Uma linha por origem e horizonte: ``origem``, ``h``, ``realizado``,
        ``probit``, ``repete`` (meta + h × última decisão), ``manutencao``
        (meta da origem) e ``focus`` (mediana do Focus para a reunião, na data
        da origem), todos em % a.a.
    """
    fs = dados["focus_selic"]
    out = []
    idx = list(amostra.index[amostra["data"] >= pd.Timestamp(inicio)])
    for i in idx:
        if i + h > amostra.index[-1]:
            break
        m = Probit(amostra.loc[:i])
        l = amostra.loc[i]
        x0 = {r: l[r] for r in REGRESSORES}
        x0["dprev"] = l["delta"]
        f12 = l["meta_antes"] - l["juro_real"]   # expectativa de inflação na origem
        sim = simular(m, x0, l["meta_depois"], f12, n=h, sims=sims, semente=int(i))
        media = sim["metas"].mean(0)
        for k in range(1, h + 1):
            alvo = amostra.loc[i + k]
            f = fs[(fs["Reuniao"] == alvo["reuniao"]) & (fs["Data"] <= l["data"] + pd.Timedelta(days=1))]
            out.append({"origem": l["reuniao"], "h": k, "realizado": alvo["meta_depois"], "probit": float(media[k - 1]),
                        "repete": l["meta_depois"] + k * l["delta"], "manutencao": l["meta_depois"],
                        "focus": float(f.loc[f["Data"].idxmax(), "Mediana"]) if len(f) else np.nan})
    return pd.DataFrame(out)


def metricas_trajetoria(oos: pd.DataFrame):
    """RMSE da meta Selic por horizonte e previsão.

    Parameters
    ----------
    oos : pandas.DataFrame
        Saída de `avaliar_trajetoria`.

    Returns
    -------
    dict
        ``{h: {previsão: rmse}}``, p.p.
    """
    out = {}
    for k, g in oos.groupby("h"):
        out[int(k)] = {c: round(float(np.sqrt(((g[c] - g["realizado"]) ** 2).mean())), 3)
                       for c in ["probit", "repete", "manutencao", "focus"]}
    return out

"""
Satélite do FPAS: cópia da pipeline da skill ipca-mensal (scripts/ipca_sessao.py),
com a coleta trocada pela do QPM. A especificação (grupos, drivers, âncora,
eventos, avaliação) é a mesma; mudanças devem ir também para a skill e para a
pipeline R (scripts/R).

Projecao mensal do IPCA - livres (alimentacao no domicilio, industriais,
servicos) e administrados (agregado). Replica em Python a pipeline R
(00_setup a 05_resultados) para rodar na sessao sem R.

Uso: ``python3 ipca_sessao.py --saida DIR [--cache DIR]``
Depois: ``python3 figura.py --saida DIR`` (fan chart do IPCA 12m no Padrao Macro)
"""
import argparse, json, os, time, urllib.request, urllib.parse
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy import stats

# ---------------- 00_setup ----------------
COD = dict(ipca=433, livres=11428, adm=4449, alim=27864, ind=27863, serv=10844,
           ptax=3698, icbr=27574, icbr_agro=27575, icbr_metal=27576, icbr_energia=27577)
DATA_INICIO = "2004-01-01"
COMPONENTES = ["alim", "ind", "serv", "adm"]
LIVRES = ["alim", "ind", "serv"]
AR_P = 2
LAGS_DRIVER = [1, 2, 3]
DRIVERS = {  # 100*dlog, lags 1..3; icbr em US$ (BRL / PTAX media)
    "alim": ["icbr_agro_usd", "ptax"],
    "ind":  ["icbr_usd", "ptax"],
    "serv": [],
    "adm":  ["icbr_energia_usd", "ptax"],
}
INERCIA = {"serv": True}          # IPCA 12m em t-1
EXCLUI_COVID = ("2020-03-01", "2020-12-01")
LIMIAR_OUTLIER = 3.5              # |resid| / (1.4826*MAD)
JANELA_PESOS = 24                 # meses para estimar pesos
EVENTOS = pd.DataFrame([          # impacto conhecido no IPCA (p.p.), entra no administrados
    dict(date="2026-08-01", impacto_ipca_pp=-0.33, desc="Bonus de Itaipu nas faturas de agosto"),
    dict(date="2026-09-01", impacto_ipca_pp=+0.33, desc="Fim do bonus de Itaipu (reversao)"),
])
EVENTOS["date"] = pd.to_datetime(EVENTOS["date"])
OOS_INICIO = "2012-12-01"
H_AVAL = [1, 2, 3, 6, 12]
Z80, Z95 = 1.2816, 1.96
PTAX_FUTURO = None                # FPAS: 100·Δlog mensal da PTAX nos meses projetados (modo condicionado)
CORTE_COVID = ("2020-01-01", "2021-12-31")
ANCORA_AGREGADA = True            # media de longo prazo do IPCA = expectativa 12m (componentes mantem gaps relativos)


def periodo(d):
    """Subperíodo de uma data para a avaliação: pré-COVID, COVID ou pós-COVID.

    Parameters
    ----------
    d : pandas.Timestamp
        Data (mês).

    Returns
    -------
    str
        ``"pre-COVID"``, ``"COVID"`` (2020–2021) ou ``"pos-COVID"``.
    """
    if d < pd.Timestamp(CORTE_COVID[0]): return "pre-COVID"
    if d <= pd.Timestamp(CORTE_COVID[1]): return "COVID"
    return "pos-COVID"

# ---------------- 01_coleta ----------------
# No FPAS, a coleta usa a base comum (fpas/dados.py), que tenta de novo quando
# a API do SGS devolve erro ou página HTML e guarda cópia local.
from fpas import dados as _dados

FONTES = {}  # fonte efetiva de cada série (FPAS)


def sgs(c):
    """Série do SGS pela coleta comum do FPAS, com cópia local de reserva.

    Parameters
    ----------
    c : int
        Código da série no SGS.

    Returns
    -------
    pandas.Series
        Série na unidade e frequência do SGS (mensal no satélite).
    """
    s, FONTES[c] = _dados.serie_sgs(c, "01/01/2000")
    return s


def olinda(ent, flt, sel):
    """Consulta à API Olinda de expectativas do BCB.

    Parameters
    ----------
    ent : str
        Recurso (por exemplo, ``"ExpectativaMercadoMensais"``).
    flt : str
        Filtro OData.
    sel : str
        Campos, separados por vírgula.

    Returns
    -------
    pandas.DataFrame
        Registros devolvidos pela API.
    """
    return _dados.olinda(ent, flt, sel)


def coleta(cache):
    """Coleta as séries mensais do satélite e o Focus.

    Parameters
    ----------
    cache : str
        Pasta de cache (``dados.pkl``); vazia para não usar cache.

    Returns
    -------
    dict
        ``df``: IPCA, grupos, livres, PTAX e IC-Br (variação mensal em % ou
        nível), mensal, mais a expectativa 12 meses do Focus (``exp12``, %);
        ``fm`` e ``fa``: Focus mensal e anual.
    """
    f = os.path.join(cache, "dados.pkl")
    if cache and os.path.exists(f):
        return pd.read_pickle(f)
    df = pd.DataFrame({k: sgs(c) for k, c in COD.items()}).sort_index()
    fm = olinda("ExpectativaMercadoMensais", "Indicador eq 'IPCA' and baseCalculo eq 0 and Data ge '2011-01-01'",
                "Data,DataReferencia,Mediana")
    fa = olinda("ExpectativasMercadoAnuais",
                "(Indicador eq 'IPCA' or Indicador eq 'IPCA Livres' or Indicador eq 'IPCA Administrados') "
                "and baseCalculo eq 0 and Data ge '2011-01-01'", "Indicador,Data,DataReferencia,Mediana")
    f12 = olinda("ExpectativasMercadoInflacao12Meses",
                 "Indicador eq 'IPCA' and Suavizada eq 'S' and baseCalculo eq 0", "Data,Mediana")
    f12["Data"] = pd.to_datetime(f12["Data"])
    df["exp12"] = f12.set_index("Data")["Mediana"].resample("MS").mean()
    out = dict(df=df, fm=fm, fa=fa)
    if cache:
        os.makedirs(cache, exist_ok=True)
        pd.to_pickle(out, f)
    return out

# ---------------- 02_tratamento ----------------
def tratamento(df):
    """Variáveis derivadas da base mensal.

    Parameters
    ----------
    df : pandas.DataFrame
        Saída de `coleta` (``df``).

    Returns
    -------
    pandas.DataFrame
        Base mensal desde `DATA_INICIO`, com IC-Br em dólar, 100·Δlog de PTAX e
        IC-Br (``d_*``, %), IPCA 12 meses (%), âncora mensal (expectativa 12
        meses do Focus em taxa mensal equivalente, %) e o desvio do IPCA 12 meses
        em relação à expectativa (``gap12``, p.p., defasado um mês).
    """
    df = df.loc[DATA_INICIO:].copy()
    for s in ["icbr", "icbr_agro", "icbr_energia", "icbr_metal"]:
        df[s + "_usd"] = df[s] / df["ptax"]
    for s in ["ptax", "icbr_usd", "icbr_agro_usd", "icbr_energia_usd"]:
        df["d_" + s] = 100 * np.log(df[s]).diff()
    df["ipca_12m"] = 100 * ((1 + df["ipca"] / 100).rolling(12).apply(np.prod, raw=True) - 1)
    # ancora: expectativa Focus 12m (media do mes t-1) em taxa mensal equivalente
    df["e_mensal"] = 100 * ((1 + df["exp12"].shift(1) / 100) ** (1 / 12) - 1)
    df["gap12"] = (df["ipca_12m"] - df["exp12"]).shift(1)
    df = df.dropna(subset=["ipca"])
    # teste da identidade livres = soma ponderada dos tres grupos (checagem de codigos)
    return df

# ---------------- pesos ----------------
def estima_pesos(df, T, comps=COMPONENTES, alvo="ipca"):
    """Pesos dos grupos do IPCA a partir da identidade de agregação.

    Resolve ``min Σ_t (Σ_c w0_c·R_c,t·(π_c,t − π_t))²`` com ``Σ w0 = 1`` e
    ``w0 ≥ 0`` na janela de `JANELA_PESOS` meses e propaga os pesos pelos
    preços relativos até T+1.

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal (variações em %).
    T : pandas.Timestamp
        Último mês observado.
    comps : list of str, optional
        Componentes.
    alvo : str, default "ipca"
        Agregado.

    Returns
    -------
    pesos : pandas.Series
        Pesos válidos para T+1 (somam 1).
    erro : float
        Raiz do erro quadrático médio da identidade na janela, p.p. por mês.
    """
    j = df.loc[:T].tail(JANELA_PESOS)
    P = j[comps].values / 100; pi = j[alvo].values / 100
    R = np.vstack([np.ones(len(comps)), np.cumprod(1 + P, axis=0)[:-1]])
    A = R * (P - pi[:, None])
    k = len(comps)
    res = minimize(lambda w: np.sum((A @ w) ** 2) * 1e6, np.ones(k) / k, method="SLSQP",
                   bounds=[(0, 1)] * k, constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}])
    w0 = res.x
    w_T = w0 * R[-1] * (1 + P[-1]); w_T = w_T / w_T.sum()      # peso valido para T+1
    ajuste = (A @ w0) / (R @ w0)                                  # erro de identidade (p.p./100)
    return pd.Series(w_T, index=comps), float(np.sqrt(np.mean(ajuste ** 2)) * 100)

# ---------------- 04_estimacao ----------------
def ajusta_eventos(df, pesos_adm):
    """Remove do administrados o impacto de eventos conhecidos.

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal.
    pesos_adm : float
        Peso do administrados no IPCA.

    Returns
    -------
    pandas.Series
        Variação mensal do administrados, %, sem os eventos de `EVENTOS`.
    """
    adj = df["adm"].copy()
    for _, e in EVENTOS.iterrows():
        if e["date"] in adj.index:
            adj.loc[e["date"]] -= e["impacto_ipca_pp"] / pesos_adm
    return adj

def monta_X(y, df, c, idx):
    """Regressores de um componente para as datas pedidas.

    Dummies mensais, `AR_P` defasagens do próprio componente, defasagens 1 a 3
    dos drivers (`DRIVERS`) e, nos serviços, o desvio do IPCA 12 meses em
    relação à expectativa.

    Parameters
    ----------
    y : pandas.Series
        Componente (desvio em relação à âncora, p.p. por mês), histórico e
        previsões.
    df : pandas.DataFrame
        Base mensal com os drivers.
    c : str
        Componente (``alim``, ``ind``, ``serv`` ou ``adm``).
    idx : pandas.DatetimeIndex
        Meses.

    Returns
    -------
    pandas.DataFrame
        Matriz de regressores, mensal.
    """
    cols = {}
    mes = np.array([d.month for d in idx])
    for m in range(1, 13): cols[f"m{m}"] = (mes == m).astype(float)
    for p in range(1, AR_P + 1):
        cols[f"ar{p}"] = y.shift(p).reindex(idx).values
    for drv in DRIVERS[c]:
        for l in LAGS_DRIVER:
            cols[f"{drv}_l{l}"] = df["d_" + drv].shift(l).reindex(idx).values
    if INERCIA.get(c):
        cols["gap12_l1"] = df["gap12"].reindex(idx).values
    return pd.DataFrame(cols, index=idx)

def mascara_exclusao(idx, excl, nlag):
    """Marca meses excluídos da estimação e os que dependem deles por defasagem.

    Parameters
    ----------
    idx : pandas.DatetimeIndex
        Meses da amostra.
    excl : list of pandas.Timestamp
        Meses excluídos (COVID e outliers).
    nlag : int
        Maior defasagem do modelo.

    Returns
    -------
    pandas.Series of bool
        ``True`` nos meses a excluir.
    """
    ex = pd.Series(False, index=idx)
    for d in excl:
        for l in range(0, nlag + 1):
            dd = d + pd.DateOffset(months=l)
            if dd in ex.index: ex.loc[dd] = True
    return ex

def estima_componente(y, df, c, T):
    """Estima o modelo de um componente por MQO robusto a outliers.

    Exclui 2020 (COVID) e, em duas passagens, os resíduos acima de
    `LIMIAR_OUTLIER` desvios robustos (MAD).

    Parameters
    ----------
    y : pandas.Series
        Componente em desvio da âncora, p.p. por mês.
    df : pandas.DataFrame
        Base mensal.
    c : str
        Componente.
    T : pandas.Timestamp
        Último mês da estimação.

    Returns
    -------
    dict
        Coeficientes (``b``), observações, desvio dos resíduos (p.p. por mês),
        R², outliers, resíduos e valores ajustados.
    """
    idx = y.loc[:T].index
    X = monta_X(y, df, c, idx)
    covid = [d for d in idx if pd.Timestamp(EXCLUI_COVID[0]) <= d <= pd.Timestamp(EXCLUI_COVID[1])]
    nlag = max(AR_P, max(LAGS_DRIVER) if DRIVERS[c] else 0)
    excl = list(covid)
    for it in range(2):
        m = ~mascara_exclusao(idx, excl, nlag) & X.notna().all(axis=1) & y.loc[idx].notna()
        b, *_ = np.linalg.lstsq(X[m].values, y.loc[idx][m].values, rcond=None)
        res = y.loc[idx] - X.values @ b
        sc = 1.4826 * np.median(np.abs(res[m] - np.median(res[m])))
        out = [d for d in idx[m] if abs(res.loc[d]) > LIMIAR_OUTLIER * sc]
        excl = sorted(set(covid) | set(out))
    m = ~mascara_exclusao(idx, excl, nlag) & X.notna().all(axis=1) & y.loc[idx].notna()
    b, *_ = np.linalg.lstsq(X[m].values, y.loc[idx][m].values, rcond=None)
    fitted = pd.Series(X.fillna(0).values @ b, index=idx)
    resid = (y.loc[idx] - fitted)[m]
    outl = [d for d in excl if d not in covid]
    return dict(b=pd.Series(b, index=X.columns), n=int(m.sum()), sigma=float(resid.std(ddof=len(b))),
                r2=float(1 - resid.var() / y.loc[idx][m].var()), outliers=outl, resid=resid, fitted=fitted)

def aplica_ancora(modelos, w):
    """Ancora a média de longo prazo do IPCA na expectativa 12 meses.

    Desloca as sazonais de cada componente para que a média de longo prazo
    ponderada dos desvios (componente − expectativa) seja zero; os componentes
    mantêm os desvios relativos entre si.

    Parameters
    ----------
    modelos : dict
        Modelos de `estima_componente`, por componente (alterados no lugar).
    w : pandas.Series
        Pesos dos componentes.

    Returns
    -------
    float
        Deslocamento aplicado, p.p. por mês.
    """
    meses = [f"m{m}" for m in range(1, 13)]; lr = {}
    for c, m in modelos.items():
        phi = sum(m["b"].get(f"ar{p}", 0) for p in range(1, AR_P + 1))
        lr[c] = (m["b"][meses].mean(), phi)
    delta = sum(w[c] * lr[c][0] / (1 - lr[c][1]) for c in modelos)
    for c, m in modelos.items():
        m["b"] = m["b"].copy(); m["b"][meses] -= delta * (1 - lr[c][1])
    return delta

def projeta(df, T, H, eventos_futuros=True, eventos_ate=None, ancora=None):
    """Projeta os componentes e o IPCA, mês a mês, de T+1 a T+H.

    Os drivers futuros (câmbio e commodities) ficam constantes (Δlog = 0) e a
    expectativa 12 meses fica no valor de T. Eventos futuros conhecidos entram no
    administrados. Os pesos evoluem com os preços relativos projetados.

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal.
    T : pandas.Timestamp
        Origem (último mês observado).
    H : int
        Horizonte, em meses.
    eventos_futuros : bool, default True
        Somar os eventos posteriores a `eventos_ate`.
    eventos_ate : pandas.Timestamp, optional
        Último mês com eventos já conhecidos (padrão: T).
    ancora : bool, optional
        Aplicar `aplica_ancora` (padrão: `ANCORA_AGREGADA`).

    Returns
    -------
    P : pandas.DataFrame
        Projeção mensal de cada componente, do IPCA e dos livres, %.
    w : pandas.Series
        Pesos em T+1.
    erro_id : float
        Erro da identidade dos pesos, p.p. por mês.
    modelos : dict
        Modelos estimados.
    pesos_t : pandas.DataFrame
        Pesos mês a mês na projeção.
    """
    w, err_id = estima_pesos(df, T)
    datas = pd.date_range(T + pd.DateOffset(months=1), periods=H, freq="MS")
    dfx = df.loc[:T].copy().reindex(df.loc[:T].index.append(datas))
    for s in ["d_ptax", "d_icbr_usd", "d_icbr_agro_usd", "d_icbr_energia_usd"]:
        dfx.loc[datas, s] = 0.0
    # FPAS, modo condicionado: trajetória de câmbio da casa (só meses futuros;
    # as origens da avaliação pseudo-OOS ficam como na skill)
    if PTAX_FUTURO is not None:
        dp = PTAX_FUTURO.reindex(datas)
        dfx.loc[datas, "d_ptax"] = dp.fillna(0.0).values
    exp_T = dfx.loc[T, "exp12"]                                  # expectativa mantida constante
    e_fut = 100 * ((1 + exp_T / 100) ** (1 / 12) - 1)
    dfx.loc[datas, "e_mensal"] = e_fut
    dfx.loc[datas[0], "gap12"] = dfx.loc[T, "ipca_12m"] - exp_T
    ys, modelos = {}, {}
    ev_ate = eventos_ate if eventos_ate is not None else T
    for c in COMPONENTES:
        y = dfx[c].copy()
        if c == "adm":
            for _, e in EVENTOS.iterrows():
                if e["date"] <= ev_ate and e["date"] in y.index and not np.isnan(y.loc[e["date"]]):
                    y.loc[e["date"]] -= e["impacto_ipca_pp"] / w["adm"]
        y = y - dfx["e_mensal"]                                     # desvio em relacao a ancora
        mod = estima_componente(y, dfx, c, T)
        # lags contaminados por outlier -> valor ajustado do modelo
        for d in mod["outliers"]:
            if d > T - pd.DateOffset(months=AR_P): y.loc[d] = mod["fitted"].loc[d]
        ys[c], modelos[c] = y, mod
    delta = aplica_ancora(modelos, w) if (ANCORA_AGREGADA if ancora is None else ancora) else 0.0
    # recursao conjunta (ipca_12m alimenta servicos)
    peso = w.copy(); prev = {c: [] for c in COMPONENTES + ["ipca", "livres"]}; pesos_t = []
    for d in datas:
        v = {}
        for c in COMPONENTES:
            X = monta_X(ys[c], dfx, c, pd.DatetimeIndex([d]))
            vz = float((X.values @ modelos[c]["b"].values)[0])
            ys[c].loc[d] = vz; v[c] = vz + e_fut
        v_pub = dict(v)
        if eventos_futuros:
            for _, e in EVENTOS.iterrows():
                if e["date"] == d and e["date"] > ev_ate:
                    v_pub["adm"] += e["impacto_ipca_pp"] / peso["adm"]
        ipca = sum(peso[c] * v_pub[c] for c in COMPONENTES)
        wl = peso[LIVRES] / peso[LIVRES].sum()
        livres = sum(wl[c] * v_pub[c] for c in LIVRES)
        for c in COMPONENTES: prev[c].append(v_pub[c])
        prev["ipca"].append(ipca); prev["livres"].append(livres); pesos_t.append(peso.copy())
        dfx.loc[d, "ipca"] = ipca
        hist = dfx["ipca"].loc[:d].tail(12).values / 100
        dfx.loc[d, "ipca_12m"] = 100 * (np.prod(1 + hist) - 1)
        prox = d + pd.DateOffset(months=1)
        if prox in dfx.index: dfx.loc[prox, "gap12"] = dfx.loc[d, "ipca_12m"] - exp_T
        peso = peso * (1 + np.array([v_pub[c] for c in COMPONENTES]) / 100); peso = peso / peso.sum()
    P = pd.DataFrame(prev, index=datas); P.attrs["delta_ancora"] = delta
    return P, w, err_id, modelos, pd.DataFrame(pesos_t, index=datas)

# benchmarks
def direto(df, T, H):
    """Benchmark: modelo direto do IPCA cheio (sazonais e AR sobre o desvio da
    âncora).

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal.
    T : pandas.Timestamp
        Origem.
    H : int
        Horizonte, em meses.

    Returns
    -------
    pandas.Series
        IPCA projetado, variação mensal, %.
    """
    y = (df["ipca"] - df["e_mensal"]).copy()
    idx = y.loc[:T].index
    e_fut = 100 * ((1 + df.loc[T, "exp12"] / 100) ** (1 / 12) - 1)
    def X_(yy, ii):
        mes = np.array([d.month for d in ii]); cols = {}
        for m in range(1, 13): cols[f"m{m}"] = (mes == m).astype(float)
        for p in range(1, AR_P + 1): cols[f"ar{p}"] = yy.shift(p).reindex(ii).values
        return pd.DataFrame(cols, index=ii)
    X = X_(y, idx)
    covid = [d for d in idx if pd.Timestamp(EXCLUI_COVID[0]) <= d <= pd.Timestamp(EXCLUI_COVID[1])]
    m = ~mascara_exclusao(idx, covid, AR_P) & X.notna().all(axis=1)
    b, *_ = np.linalg.lstsq(X[m].values, y.loc[idx][m].values, rcond=None)
    datas = pd.date_range(T + pd.DateOffset(months=1), periods=H, freq="MS")
    y = y.loc[:T].reindex(idx.append(datas)); out = []
    for d in datas:
        v = float((X_(y, pd.DatetimeIndex([d])).values @ b)[0]); y.loc[d] = v; out.append(v + e_fut)
    return pd.Series(out, index=datas)

def sazonal_ingenuo(df, T, H, anos=5):
    """Benchmark: média do mesmo mês nos últimos anos.

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal.
    T : pandas.Timestamp
        Origem.
    H : int
        Horizonte, em meses.
    anos : int, default 5
        Anos na média.

    Returns
    -------
    pandas.Series
        IPCA projetado, variação mensal, %.
    """
    datas = pd.date_range(T + pd.DateOffset(months=1), periods=H, freq="MS")
    h = df["ipca"].loc[:T]
    return pd.Series([h[h.index.month == d.month].tail(anos).mean() for d in datas], index=datas)

def focus_mensal_em(fm, data_corte, datas):
    """Focus mensal do IPCA disponível numa data de corte.

    Parameters
    ----------
    fm : pandas.DataFrame
        Focus mensal (`coleta`).
    data_corte : pandas.Timestamp
        Data da informação.
    datas : pandas.DatetimeIndex
        Meses de referência.

    Returns
    -------
    pandas.Series
        Mediana do último boletim até o corte, variação mensal, %.
    """
    f = fm[fm["Data"] <= data_corte]
    if f.empty: return pd.Series(np.nan, index=datas)
    ult = f["Data"].max(); f = f[f["Data"] == ult]
    mp = {pd.to_datetime("01/" + r, format="%d/%m/%Y"): v for r, v in zip(f["DataReferencia"], f["Mediana"])}
    return pd.Series([mp.get(d, np.nan) for d in datas], index=datas)

def focus_anual_em(fa, data_corte, ano, ind="IPCA"):
    """Focus anual disponível numa data de corte.

    Parameters
    ----------
    fa : pandas.DataFrame
        Focus anual (`coleta`).
    data_corte : pandas.Timestamp
        Data da informação.
    ano : int
        Ano de referência.
    ind : str, default "IPCA"
        Indicador do Focus.

    Returns
    -------
    float
        Mediana do último boletim até o corte, % no ano (NaN se não houver).
    """
    f = fa[(fa["Indicador"] == ind) & (fa["Data"] <= data_corte) & (fa["DataReferencia"] == str(ano))]
    if f.empty: return np.nan
    return float(f.loc[f["Data"] == f["Data"].max(), "Mediana"].iloc[0])

def acum(x):
    """Variação acumulada de uma sequência de variações.

    Parameters
    ----------
    x : array_like
        Variações por período, %.

    Returns
    -------
    float
        Variação acumulada, %.
    """
    return 100 * (np.prod(1 + np.asarray(x) / 100) - 1)

def dm_test(e1, e2, h=1):
    """Teste de Diebold-Mariano com perda quadrática.

    Variância de longo prazo de Newey-West com h − 1 defasagens. H0: mesma
    acurácia.

    Parameters
    ----------
    e1, e2 : array_like
        Erros de previsão do modelo e do comparador.
    h : int, default 1
        Horizonte (meses).

    Returns
    -------
    estat : float
        Estatística; negativa indica que o modelo 1 erra menos.
    p : float
        Valor-p bicaudal (t de Student, n − 1 graus de liberdade).
    n : int
        Número de pares válidos (estatística NaN se n < 10).
    """
    d = np.asarray(e1) ** 2 - np.asarray(e2) ** 2; d = d[~np.isnan(d)]; n = len(d)
    if n < 10: return np.nan, np.nan, n
    g0 = np.var(d); lrv = g0
    for k in range(1, h):
        lrv += 2 * (1 - k / h) * np.cov(d[k:], d[:-k])[0, 1]
    st = d.mean() / np.sqrt(lrv / n)
    return float(st), float(2 * (1 - stats.t.cdf(abs(st), n - 1))), n

# ---------------- 03 + 05 ----------------
def main():
    """Pipeline completa da skill ``ipca-mensal``: coleta, estimação, projeção até
    dezembro do ano seguinte e avaliação pseudo-OOS. Grava ``resultados.json`` e
    ``base.pkl`` em ``--saida``.
    """
    ap = argparse.ArgumentParser(); ap.add_argument("--saida", required=True); ap.add_argument("--cache", default="")
    a = ap.parse_args(); os.makedirs(a.saida, exist_ok=True)
    raw = coleta(a.cache); df = tratamento(raw["df"])
    df.to_pickle(os.path.join(a.saida, "base.pkl"))
    fm = raw["fm"].copy(); fm["Data"] = pd.to_datetime(fm["Data"])
    fa = raw["fa"].copy(); fa["Data"] = pd.to_datetime(fa["Data"])
    R = {}

    # checagem de codigos: identidade livres
    wl, e_liv = estima_pesos(df, df.index[-1], LIVRES, "livres")
    wa, e_tot = estima_pesos(df, df.index[-1], ["livres", "adm"], "ipca")
    R["checagem"] = dict(erro_identidade_livres_pp=round(e_liv, 4), erro_identidade_ipca_pp=round(e_tot, 4))

    # diagnosticos (ADF / KPSS) nas series m/m
    from statsmodels.tsa.stattools import adfuller, kpss
    diag = {}
    for c in COMPONENTES + ["ipca"]:
        s = df[c].loc[:"2019-12"].dropna()
        adf_p = adfuller(s, regression="c", autolag="AIC", result_object=False)[1]
        import warnings; warnings.simplefilter("ignore")
        kp = kpss(s, regression="c", nlags="auto")[1]
        diag[c] = dict(adf_p=round(float(adf_p), 3), kpss_p=round(float(kp), 3))
    R["diagnosticos"] = diag

    T = df.index[-1]
    H = (12 - T.month) + 12
    prev, w, err_id, mods, pesos = projeta(df, T, H)
    R["origem"] = T.strftime("%Y-%m"); R["H"] = H; R["delta_ancora_pp_mes"] = round(float(prev.attrs["delta_ancora"]), 4)
    R["pesos_T1"] = {k: round(float(v), 4) for k, v in w.items()}
    R["erro_identidade_pesos_pp"] = round(err_id, 4)
    R["modelos"] = {c: dict(n=m["n"], sigma=round(m["sigma"], 3), r2=round(m["r2"], 3),
                            outliers=[d.strftime("%Y-%m") for d in m["outliers"]],
                            coef={k: round(float(v), 4) for k, v in m["b"].items() if not k.startswith("m")})
                    for c, m in mods.items()}
    # Ljung-Box nos residuos
    from statsmodels.stats.diagnostic import acorr_ljungbox
    for c, m in mods.items():
        R["modelos"][c]["ljungbox_p12"] = round(float(acorr_ljungbox(m["resid"], lags=[12])["lb_pvalue"].iloc[0]), 3)

    # ---- pseudo-OOS ----
    origens = df.loc[OOS_INICIO:].index[:-1]
    linhas, anuais = [], []
    for To in origens:
        Ho = (12 - To.month) + 12
        p, *_ = projeta(df, To, Ho, eventos_futuros=False)
        psa, *_ = projeta(df, To, Ho, eventos_futuros=False, ancora=False)
        pdir = direto(df, To, Ho); pnv = sazonal_ingenuo(df, To, Ho)
        corte = To + pd.DateOffset(months=1, days=14)       # ~15 do mes seguinte (apos divulgacao)
        pfo = focus_mensal_em(fm, corte, p.index)
        for h, d in enumerate(p.index, 1):
            if d not in df.index: break
            linhas.append(dict(origem=To, data=d, h=h, obs=df.loc[d, "ipca"],
                               bottom_up=p.loc[d, "ipca"], sem_ancora=psa.loc[d, "ipca"], direto=pdir.loc[d], sazonal=pnv.loc[d],
                               focus=pfo.loc[d], livres_obs=df.loc[d, "livres"], livres_prev=p.loc[d, "livres"],
                               adm_obs=df.loc[d, "adm"], adm_prev=p.loc[d, "adm"]))
        for ano in [To.year, To.year + 1]:
            fim = pd.Timestamp(f"{ano}-12-01")
            if fim not in df.index or (ano == To.year and To.month == 12): continue
            ini = pd.Timestamp(f"{ano}-01-01")
            obs_ano = acum(df.loc[ini:fim, "ipca"])
            real = df.loc[ini:To, "ipca"] if To >= ini else pd.Series(dtype=float)
            k = (fim.year - To.year) * 12 + fim.month - To.month
            def acm(serie): return acum(np.concatenate([real.values, serie.loc[max(ini, To + pd.DateOffset(months=1)):fim].values]))
            anuais.append(dict(origem=To, ano=ano, k=k, obs=obs_ano, bottom_up=acm(p["ipca"]), sem_ancora=acm(psa["ipca"]), direto=acm(pdir),
                               sazonal=acm(pnv), focus=focus_anual_em(fa, corte, ano)))
    L = pd.DataFrame(linhas); A = pd.DataFrame(anuais)
    L["periodo"] = L["data"].map(periodo); A["periodo"] = A["origem"].map(periodo)
    mods_ = ["bottom_up", "sem_ancora", "direto", "sazonal", "focus"]
    for m in mods_:
        L["e_" + m] = L["obs"] - L[m]; A["e_" + m] = A["obs"] - A[m]
    L.to_pickle(os.path.join(a.saida, "oos_mensal.pkl")); A.to_pickle(os.path.join(a.saida, "oos_anual.pkl"))

    def rmse(e): e = np.asarray(e, float); e = e[~np.isnan(e)]; return float(np.sqrt(np.mean(e ** 2))) if len(e) else np.nan
    tab = {}
    for h in H_AVAL:
        Lh = L[L["h"] == h]; exc = Lh[Lh["periodo"] != "COVID"]
        comum = exc.dropna(subset=["focus"])
        tab[h] = {m: dict(geral=round(rmse(Lh["e_" + m]), 3), ex_covid=round(rmse(exc["e_" + m]), 3),
                          comum_focus=round(rmse(comum["e_" + m]), 3)) for m in mods_}
        tab[h]["n_comum_focus"] = int(len(comum))
        tab[h]["livres_ex_covid"] = round(rmse(exc["livres_obs"] - exc["livres_prev"]), 3)
        tab[h]["adm_ex_covid"] = round(rmse(exc["adm_obs"] - exc["adm_prev"]), 3)
    R["rmse_mensal"] = tab
    dm = {}
    for h in [1, 3]:
        Lh = L[(L["h"] == h) & (L["periodo"] != "COVID")].dropna(subset=["focus"])
        dm[h] = {b: dict(zip(["estat", "p", "n"], dm_test(Lh["e_bottom_up"], Lh["e_" + b], h)))
                 for b in ["sazonal", "direto", "sem_ancora", "focus"]}
    R["dm_mensal_ex_covid"] = dm
    # anual por meses restantes
    an = {}
    for k in sorted(A["k"].unique()):
        Ak = A[(A["k"] == k) & (A["periodo"] != "COVID")]; Akf = Ak.dropna(subset=["focus"])
        an[int(k)] = dict(n=int(len(Ak)), **{m: round(rmse(Ak["e_" + m]), 3) for m in mods_},
                          bottom_up_comum=round(rmse(Akf["e_bottom_up"]), 3), focus_comum=round(rmse(Akf["e_focus"]), 3),
                          vies_bottom_up=round(float(Ak["e_bottom_up"].mean()), 3))
    R["rmse_anual_por_k"] = an

    # ---- bandas e resultado ----
    rm_h = L[L["periodo"] != "COVID"].groupby("h")["e_bottom_up"].apply(rmse)
    prev["rmse_h"] = [rm_h.get(h, rm_h.iloc[-1]) for h in range(1, H + 1)]
    ano0, ano1 = T.year, T.year + 1
    real0 = df.loc[f"{ano0}-01-01":T]
    res_anual = {}
    for ano in [ano0, ano1]:
        fim = pd.Timestamp(f"{ano}-12-01"); k = (ano - T.year) * 12 + 12 - T.month
        base = real0 if ano == ano0 else df.iloc[0:0]
        pp = prev.loc[f"{ano}-01-01":fim]
        val = {s: acum(np.concatenate([base[s].values, pp[s].values])) for s in ["ipca", "livres", "adm"]}
        # rmse por k: usa bottom_up ex-COVID; se k sem amostra, usa o maior disponivel
        ks = R["rmse_anual_por_k"]; kk = k if k in ks else max(ks)
        s = ks[kk]["bottom_up"]
        res_anual[ano] = dict(k=k, ipca=round(val["ipca"], 2), livres=round(val["livres"], 2), adm=round(val["adm"], 2),
                              rmse=s, b80=[round(val["ipca"] - Z80 * s, 2), round(val["ipca"] + Z80 * s, 2)],
                              b95=[round(val["ipca"] - Z95 * s, 2), round(val["ipca"] + Z95 * s, 2)],
                              focus=dict(ipca=focus_anual_em(fa, fa["Data"].max(), ano),
                                         livres=focus_anual_em(fa, fa["Data"].max(), ano, "IPCA Livres"),
                                         adm=focus_anual_em(fa, fa["Data"].max(), ano, "IPCA Administrados")))
    R["anual"] = res_anual
    R["focus_data"] = fa["Data"].max().strftime("%Y-%m-%d")
    pfo = focus_mensal_em(fm, fm["Data"].max(), prev.index)
    prev["focus"] = pfo.values
    R["mensal"] = {d.strftime("%Y-%m"): {k: (None if pd.isna(v) else round(float(v), 3)) for k, v in r.items()}
                   for d, r in prev.iterrows()}
    ult = df.tail(12)
    R["observado_12m"] = {d.strftime("%Y-%m"): {c: float(ult.loc[d, c]) for c in ["ipca", "livres", "adm", "alim", "ind", "serv"]}
                          for d in ult.index}
    R["exp12_origem"] = round(float(df["exp12"].iloc[-1]), 2)
    R["ipca_12m_atual"] = round(float(df["ipca_12m"].iloc[-1]), 2)
    R["drivers_ultimos"] = {c: round(float(df[c].iloc[-1]), 3) for c in ["ptax", "icbr_usd", "icbr_agro_usd", "icbr_energia_usd"]}
    R["eventos"] = [dict(date=e["date"].strftime("%Y-%m"), impacto_ipca_pp=e["impacto_ipca_pp"], desc=e["desc"]) for _, e in EVENTOS.iterrows()]
    json.dump(R, open(os.path.join(a.saida, "resultados.json"), "w"), indent=1, ensure_ascii=False, default=str)

    # CSV longo
    rows = []
    for d, r in prev.iterrows():
        for s in ["ipca", "livres", "adm", "alim", "ind", "serv"]:
            rows.append(dict(mes=d.strftime("%Y-%m"), tipo="projecao", serie=s, modelo="bottom-up",
                             h=list(prev.index).index(d) + 1, obs="", prev=round(r[s], 3),
                             lim80_inf=round(r[s] - Z80 * r["rmse_h"], 3) if s == "ipca" else "",
                             lim80_sup=round(r[s] + Z80 * r["rmse_h"], 3) if s == "ipca" else "",
                             focus=(round(r["focus"], 3) if s == "ipca" and not pd.isna(r["focus"]) else "")))
    for ano, v in res_anual.items():
        for s in ["ipca", "livres", "adm"]:
            rows.append(dict(mes=str(ano), tipo="projecao_anual", serie=s, modelo="bottom-up", h=v["k"], obs="",
                             prev=v[s], lim80_inf=v["b80"][0] if s == "ipca" else "", lim80_sup=v["b80"][1] if s == "ipca" else "",
                             focus=v["focus"][s]))
    for _, r in L.iterrows():
        for m in ["bottom_up", "sem_ancora", "direto", "sazonal", "focus"]:
            rows.append(dict(mes=r["data"].strftime("%Y-%m"), tipo="pseudo_oos", serie="ipca", modelo=m, h=r["h"],
                             obs=r["obs"], prev=("" if pd.isna(r[m]) else round(r[m], 3)), lim80_inf="", lim80_sup="", focus=""))
    out = pd.DataFrame(rows).replace("", np.nan)
    out.to_csv(os.path.join(a.saida, "ipca_projecao_%s.csv" % pd.Timestamp.today().strftime("%Y-%m")), index=False, na_rep="NA")
    print(json.dumps({k: R[k] for k in ["origem", "pesos_T1", "anual", "checagem"]}, indent=1, default=str))

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Satélite do FPAS: cópia da pipeline da skill nowcast-pib-trimestral
(scripts/nowcast_sessao.py), com a coleta do SGS trocada pela do QPM. A
especificação (indicadores SA, alvo, ragged edge, modelos, pseudo-OOS, DM) é a
mesma; mudanças devem ir também para a skill e para a pipeline R.

Nowcast do PIB trimestral (QoQ, dessazonalizado) via bridge equations.
Espelha a pipeline R em scripts/R/ — este arquivo existe porque o sandbox
nao tem R. Uso:

    python3 nowcast_sessao.py --saida /home/claude/nowcast_run

Grava em --saida:
    resultados.json         -> todos os numeros para escrever o relatorio
    nowcast_pib_<AAAA>t<T>.csv -> pseudo-OOS + nowcast em formato longo
"""
import argparse, json, math, sys, time, urllib.request, warnings
from datetime import date

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import adfuller, kpss

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------- parametros
DATA_INICIO = "01/01/2003"
CODIGOS_MENSAIS = {"ibc": 24364, "pim": 28503, "pmc": 28473}  # todos SA
CODIGO_PIB = 22109                     # PIB trimestral, indice SA (IBGE via SGS)
MIN_OBS_OOS = 24                       # trimestres de treino antes do 1o teste
COVID_TRIMESTRES = ["2020-04-01", "2020-07-01"]
CORTE_COVID_INI, CORTE_COVID_FIM = "2020-01-01", "2021-12-31"
EXCLUI_AR_MENSAL = ("2020-03-01", "2020-12-01")  # fora da estimacao do AR mensal
AR_P_MAX = 4

MODELOS = {
    "AR(1)":       "pib_qoq ~ pib_qoq_lag1",
    "IBC-Br":      "pib_qoq ~ ibc_qoq",
    "bridge v1":   "pib_qoq ~ ibc_qoq + pim_qoq + pmc_qoq",
    "bridge v2":   "pib_qoq ~ pib_qoq_lag1 + ibc_qoq + pim_qoq + pmc_qoq + {dummies}",
}
BENCHMARK = "AR(1)"


# ---------------------------------------------------------------- coleta
from qpm import dados as _dados  # noqa: E402  (coleta do QPM: tenta de novo e usa cópia local)


def sgs(codigo, ini=DATA_INICIO, fim=None, tentativas=4):
    """Série do SGS pela coleta do QPM, com cópia local de reserva.

    Parameters
    ----------
    codigo : int
        Código da série no SGS.
    ini : str, default DATA_INICIO
        Data inicial, ``dd/mm/aaaa``.
    fim : str, optional
        Não usado; mantido pela assinatura da skill.
    tentativas : int, default 4
        Não usado; a coleta do QPM tem as próprias tentativas.

    Returns
    -------
    pandas.Series
        Série na unidade e frequência do SGS (índices dessazonalizados, mensais
        ou trimestrais), a partir de `ini`.
    """
    f = _dados.CACHE / f"sgs_{codigo}.csv"
    try:
        s = _dados.sgs(codigo, ini)
        _dados.CACHE.mkdir(parents=True, exist_ok=True)
        s.rename("valor").to_csv(f, index_label="data")
    except Exception:
        if not f.exists():
            raise
        print(f"SGS {codigo}: download falhou; usando cópia local", flush=True)
        s = pd.read_csv(f, parse_dates=["data"]).set_index("data")["valor"]
    s = pd.to_numeric(s, errors="coerce").sort_index()
    return s[s.index >= pd.to_datetime(ini, dayfirst=True)]


def focus_trimestral_pib(ref):
    """Mediana do Focus mais recente para o PIB de um trimestre.

    O Focus trimestral do PIB é variação interanual (a/a), sem ajuste sazonal,
    e não QoQ.

    Parameters
    ----------
    ref : str
        Trimestre no formato do Focus, ``"T/AAAA"``.

    Returns
    -------
    dict
        ``data_boletim``, ``mediana_yoy`` (% a/a) e ``respondentes``; ou
        ``erro``.
    """
    base = ("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
            "ExpectativasMercadoTrimestrais")
    q = (f"?$top=1&$filter=Indicador%20eq%20'PIB%20Total'%20and%20"
         f"DataReferencia%20eq%20'{ref}'%20and%20baseCalculo%20eq%200"
         f"&$orderby=Data%20desc&$format=json")
    try:
        with urllib.request.urlopen(base + q, timeout=40) as r:
            v = json.load(r)["value"]
        if v:
            return {"data_boletim": v[0]["Data"], "mediana_yoy": v[0]["Mediana"],
                    "respondentes": v[0]["numeroRespondentes"]}
    except Exception as e:
        return {"erro": str(e)}
    return {"erro": "sem registro"}


# ---------------------------------------------------------------- validacao
def teste_sazonalidade(s):
    """Teste F de dummies mensais sobre a variação mensal, ex-2020/21.

    Uma série dessazonalizada deve ter valor-p alto; p < 0,01 indica série sem
    ajuste.

    Parameters
    ----------
    s : pandas.Series
        Índice mensal (nível).

    Returns
    -------
    F : float
        Estatística F.
    p : float
        Valor-p.
    """
    m = (np.log(s).diff() * 100).dropna()
    m = m[(m.index.year < 2020) | (m.index.year > 2021)]
    df = pd.DataFrame({"y": m.values, "mes": m.index.month})
    r = smf.ols("y ~ C(mes)", df).fit()
    return float(r.fvalue), float(r.f_pvalue)


# ---------------------------------------------------------------- ragged edge
def ar_fill(s, ate, n_meses_alvo_fim):
    """Completa a série mensal até o fim do trimestre-alvo (ragged edge).

    AR(p) em 100·Δlog, p ≤ `AR_P_MAX` escolhido por AIC, estimado com dados até
    `ate` e sem os meses da COVID.

    Parameters
    ----------
    s : pandas.Series
        Índice mensal dessazonalizado (nível).
    ate : pandas.Timestamp
        Último mês de informação.
    n_meses_alvo_fim : pandas.Timestamp
        Último mês do trimestre-alvo.

    Returns
    -------
    nivel : pandas.Series
        Série mensal estendida (nível).
    p : int
        Ordem do AR escolhida.
    previstos : list of tuple
        Meses previstos e variação mensal prevista, %.
    """
    s = s[s.index <= ate].dropna()
    y = np.log(s).diff() * 100
    ini, fim = map(pd.Timestamp, EXCLUI_AR_MENSAL)
    melhor = None
    for p in range(1, AR_P_MAX + 1):
        X = pd.concat({f"l{k}": y.shift(k) for k in range(1, p + 1)}, axis=1)
        d = pd.concat([y.rename("y"), X], axis=1).dropna()
        # tira linhas cujo y ou qualquer lag cai na janela COVID
        mask = pd.Series(True, index=d.index)
        for k in range(0, p + 1):
            idx = d.index - pd.DateOffset(months=k)
            mask &= ~((idx >= ini) & (idx <= fim))
        d = d[mask.values]
        mod = sm.OLS(d["y"], sm.add_constant(d.drop(columns="y"))).fit()
        # AIC comparavel: mesma amostra efetiva aproximada (p pequeno)
        if melhor is None or mod.aic < melhor[1].aic:
            melhor = (p, mod)
    p, mod = melhor
    hist = list(y.dropna().values)
    nivel = s.copy()
    previstos = []
    prox = s.index[-1] + pd.DateOffset(months=1)
    while prox <= n_meses_alvo_fim:
        lags = hist[-p:][::-1]
        yhat = mod.params["const"] + sum(mod.params[f"l{k+1}"] * lags[k] for k in range(p))
        hist.append(yhat)
        nivel.loc[prox] = nivel.iloc[-1] * math.exp(yhat / 100)
        previstos.append((prox.strftime("%Y-%m"), round(float(yhat), 3)))
        prox += pd.DateOffset(months=1)
    return nivel.sort_index(), p, previstos


def media_trimestral(s):
    """Média trimestral de uma série mensal e quantos meses ela tem.

    Parameters
    ----------
    s : pandas.Series
        Série mensal (nível).

    Returns
    -------
    pandas.DataFrame
        Colunas ``mean`` e ``count``, indexadas pelo primeiro dia do trimestre.
    """
    q = s.groupby(s.index.to_period("Q")).agg(["mean", "count"])
    q.index = q.index.to_timestamp()
    return q


# ---------------------------------------------------------------- avaliacao
def ajusta_e_preve(formula, treino, teste):
    """Estima uma bridge equation e prevê o trimestre de teste.

    Preditores sem variância no treino (por exemplo, dummies de COVID antes de
    2020) saem da equação.

    Parameters
    ----------
    formula : str
        Fórmula do statsmodels, com ``pib_qoq`` à esquerda.
    treino : pandas.DataFrame
        Trimestres de estimação (variações QoQ, %).
    teste : pandas.DataFrame
        Trimestre a prever.

    Returns
    -------
    previsao : float
        PIB QoQ dessazonalizado previsto, %.
    modelo : statsmodels.regression.linear_model.RegressionResultsWrapper
        Modelo estimado.
    """
    alvo, rhs = formula.split("~")
    preds = [p.strip() for p in rhs.split("+")]
    # dummies (ou qualquer preditor) sem variancia no treino saem da equacao
    vivos = [p for p in preds if treino[p].std(skipna=True) > 0]
    f = f"{alvo.strip()} ~ {' + '.join(vivos)}"
    mod = smf.ols(f, data=treino.dropna(subset=[alvo.strip()] + vivos)).fit()
    return float(mod.predict(teste).iloc[0]), mod


def dm_test(e_modelo, e_bench, h=1):
    """Teste de Diebold-Mariano com a correção de Harvey, Leybourne e Newbold.

    Perda quadrática; H0: mesma acurácia.

    Parameters
    ----------
    e_modelo, e_bench : array_like
        Erros do modelo e do benchmark (p.p. de QoQ).
    h : int, default 1
        Horizonte.

    Returns
    -------
    dict or None
        ``estat`` (negativa: modelo melhor), ``p`` e ``n``; ``None`` se n < 8 ou
        variância não positiva.
    """
    d = np.asarray(e_modelo) ** 2 - np.asarray(e_bench) ** 2
    n = len(d)
    if n < 8:
        return None
    dbar = d.mean()
    gamma = [np.sum((d[k:] - dbar) * (d[:n - k] - dbar)) / n for k in range(h)]
    var = (gamma[0] + 2 * sum(gamma[1:])) / n
    if var <= 0:
        return None
    dm = dbar / math.sqrt(var)
    hln = dm * math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    p = 2 * stats.t.cdf(-abs(hln), df=n - 1)
    return {"estat": round(hln, 3), "p": round(float(p), 4), "n": n}


def periodo(d):
    """Subperíodo de uma data: pré-COVID, COVID (2020–2021) ou pós-COVID.

    Parameters
    ----------
    d : pandas.Timestamp
        Data (trimestre).

    Returns
    -------
    str
        Rótulo do subperíodo.
    """
    if d < pd.Timestamp(CORTE_COVID_INI):
        return "pre-COVID"
    if d <= pd.Timestamp(CORTE_COVID_FIM):
        return "COVID"
    return "pos-COVID"


def metricas(df):
    """Métricas de erro de previsão.

    Parameters
    ----------
    df : pandas.DataFrame
        Coluna ``erro`` (previsto − realizado, p.p. de QoQ).

    Returns
    -------
    dict
        RMSE, MAE, viés e número de observações.
    """
    e = df["erro"].dropna()
    return {"RMSE": round(float(np.sqrt((e ** 2).mean())), 3),
            "MAE": round(float(e.abs().mean()), 3),
            "bias": round(float(e.mean()), 3), "n": int(len(e))}


# ---------------------------------------------------------------- main
def main():
    """Pipeline completa da skill ``nowcast-pib-trimestral``: coleta, ragged edge,
    nowcast por modelo, pseudo-OOS por meses de informação e Diebold-Mariano.
    Grava ``resultados.json`` e o CSV longo em ``--saida``.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    args = ap.parse_args()
    out = {"data_execucao": date.today().isoformat(), "avisos": []}

    # 1. coleta
    pib_idx = sgs(CODIGO_PIB)
    mensais = {k: sgs(c) for k, c in CODIGOS_MENSAIS.items()}
    out["fontes"] = {"pib": f"SGS {CODIGO_PIB}",
                     **{k: f"SGS {c}" for k, c in CODIGOS_MENSAIS.items()}}

    # 2. validacao: series precisam ser SA
    out["teste_sazonalidade"] = {}
    for k, s in mensais.items():
        F, p = teste_sazonalidade(s)
        out["teste_sazonalidade"][k] = {"F": round(F, 2), "p": round(p, 4)}
        if p < 0.01:
            sys.exit(f"[ABORTA] {k} parece NAO dessazonalizada (F={F:.1f}, p={p:.2g}). "
                     "Confira o codigo SGS antes de seguir.")

    pib = pd.DataFrame({"pib_idx": pib_idx})
    pib["pib_qoq"] = (pib["pib_idx"] / pib["pib_idx"].shift(1) - 1) * 100
    pib["pib_qoq_lag1"] = pib["pib_qoq"].shift(1)

    # 3. trimestre-alvo = primeiro trimestre sem PIB divulgado
    ultimo_pib = pib.index.max()
    alvo = ultimo_pib + pd.DateOffset(months=3)
    fim_alvo = alvo + pd.DateOffset(months=2)
    out["ultimo_pib"] = {"trimestre": f"{ultimo_pib.year}T{ultimo_pib.quarter}",
                         "pib_qoq": round(float(pib["pib_qoq"].iloc[-1]), 2)}
    out["alvo"] = f"{alvo.year}T{alvo.quarter}"

    meses_disp = {k: int(((s.index >= alvo) & (s.index <= fim_alvo)).sum())
                  for k, s in mensais.items()}
    out["meses_disp"] = meses_disp
    m_atual = min(meses_disp.values())
    out["m_atual"] = m_atual
    if m_atual == 0:
        out["avisos"].append("Nenhum mes do trimestre-alvo divulgado em pelo menos "
                             "um indicador: nowcast e' previsao pura (AR-fill de 3 meses).")

    # 4. base trimestral com meses completos (historico) + alvo com AR-fill
    fill_info, trim = {}, {}
    for k, s in mensais.items():
        est, p, prev = ar_fill(s, s.index.max(), fim_alvo)
        fill_info[k] = {"p_ar": p, "meses_previstos_mom": prev,
                        "ultimos_mom_obs": [(d.strftime("%Y-%m"), round(float(v), 2))
                                            for d, v in (np.log(s).diff() * 100).tail(4).items()]}
        q = media_trimestral(est)
        trim[k] = q["mean"]
    out["ragged_edge"] = fill_info
    tri = pd.DataFrame(trim)
    for k in mensais:
        tri[f"{k}_qoq"] = (tri[k] / tri[k].shift(1) - 1) * 100
    dados = pib.join(tri, how="outer")
    dados = dados[dados.index >= pd.Timestamp("2003-04-01")]
    dummies = []
    for dq in COVID_TRIMESTRES:
        nome = "d_covid_" + pd.Timestamp(dq).strftime("%Y%m")
        dados[nome] = (dados.index == pd.Timestamp(dq)).astype(int)
        dummies.append(nome)
    forms = {k: v.format(dummies=" + ".join(dummies)) for k, v in MODELOS.items()}

    hist = dados[dados.index <= ultimo_pib].dropna(
        subset=["pib_qoq", "pib_qoq_lag1", "ibc_qoq", "pim_qoq", "pmc_qoq"])
    out["amostra"] = {"ini": f"{hist.index.min().year}T{hist.index.min().quarter}",
                      "fim": f"{hist.index.max().year}T{hist.index.max().quarter}",
                      "n": int(len(hist))}

    # 5. diagnosticos (projeto: ADF + KPSS antes de estimar)
    diag = {}
    for v in ["pib_qoq", "ibc_qoq", "pim_qoq", "pmc_qoq"]:
        x = hist[v].dropna()
        adf_p = adfuller(x, autolag="AIC")[1]
        kp_p = kpss(x, regression="c", nlags="auto")[1]
        diag[v] = {"adf_p": round(float(adf_p), 4), "kpss_p": round(float(kp_p), 4)}
    out["raiz_unitaria"] = diag

    # 6. pseudo-OOS expanding window, informacao m = 1, 2, 3 meses
    registros = []
    idx = list(hist.index)
    for i in range(MIN_OBS_OOS, len(idx)):
        t = idx[i]
        treino = hist.loc[:idx[i - 1]]
        fim_t = t + pd.DateOffset(months=2)
        for m in (1, 2, 3):
            corte = t + pd.DateOffset(months=m - 1)
            linha = hist.loc[[t]].copy()
            if m < 3:  # recompoe indicadores do trimestre t com AR-fill
                for k, s in mensais.items():
                    est, _, _ = ar_fill(s, corte, fim_t)
                    q = media_trimestral(est[est.index <= fim_t])["mean"]
                    linha[f"{k}_qoq"] = (q.loc[t] / q.loc[t - pd.DateOffset(months=3)] - 1) * 100
            for nome, f in forms.items():
                try:
                    yhat, _ = ajusta_e_preve(f, treino, linha)
                except Exception:
                    continue
                registros.append({"trimestre": t, "modelo": nome, "meses_info": m,
                                  "pib_qoq_obs": float(linha["pib_qoq"].iloc[0]),
                                  "pib_qoq_pred": yhat})
    oos = pd.DataFrame(registros)
    oos["erro"] = oos["pib_qoq_obs"] - oos["pib_qoq_pred"]
    oos["periodo"] = oos["trimestre"].map(periodo)

    met = {}
    for (mod, m), g in oos.groupby(["modelo", "meses_info"]):
        chave = f"{mod}|m={m}"
        met[chave] = {"geral": metricas(g),
                      "ex-COVID": metricas(g[g["periodo"] != "COVID"])}
        for per, gp in g.groupby("periodo"):
            met[chave][per] = metricas(gp)
    out["metricas_oos"] = met

    dm = {}
    for m in (1, 2, 3):
        b = oos[(oos.modelo == BENCHMARK) & (oos.meses_info == m)].set_index("trimestre")
        for mod in MODELOS:
            if mod == BENCHMARK:
                continue
            a = oos[(oos.modelo == mod) & (oos.meses_info == m)].set_index("trimestre")
            j = a[["erro", "periodo"]].join(b[["erro"]], rsuffix="_b", how="inner")
            dm[f"{mod}|m={m}"] = {
                "geral": dm_test(j["erro"], j["erro_b"]),
                "ex-COVID": dm_test(j.loc[j.periodo != "COVID", "erro"],
                                    j.loc[j.periodo != "COVID", "erro_b"])}
    out["diebold_mariano_vs_AR1"] = dm

    # 7. nowcast: modelos in-sample em toda a historia + indicadores do alvo
    x_alvo = dados.loc[[alvo]].copy()
    x_alvo["pib_qoq_lag1"] = float(pib["pib_qoq"].iloc[-1])
    for d in dummies:
        x_alvo[d] = 0
    m_ref = max(m_atual, 1)
    now, insample = {}, {}
    for nome, f in forms.items():
        yhat, mod = ajusta_e_preve(f, hist, x_alvo)
        rmse = met[f"{nome}|m={m_ref}"]["ex-COVID"]["RMSE"]
        now[nome] = {"pib_qoq": round(yhat, 2),
                     "ic90_lo": round(yhat - 1.645 * rmse, 2),
                     "ic90_hi": round(yhat + 1.645 * rmse, 2),
                     "rmse_oos_exCOVID": rmse}
        lb = acorr_ljungbox(mod.resid, lags=[4], return_df=True)
        insample[nome] = {"r2_adj": round(float(mod.rsquared_adj), 3),
                          "coef": {k: round(float(v), 3) for k, v in mod.params.items()},
                          "p": {k: round(float(v), 4) for k, v in mod.pvalues.items()},
                          "ljung_box_4_p": round(float(lb["lb_pvalue"].iloc[0]), 4)}
    out["nowcast"] = now
    out["insample"] = insample
    out["indicadores_alvo_qoq"] = {k: round(float(x_alvo[f"{k}_qoq"].iloc[0]), 2)
                                   for k in mensais}

    # modelo preferido: menor RMSE ex-COVID no conjunto de informacao atual
    pref = min(MODELOS, key=lambda k: met[f"{k}|m={m_ref}"]["ex-COVID"]["RMSE"])
    out["modelo_preferido"] = pref

    # 8. conversao para a/a (indice SA) e Focus
    idx_alvo = pib["pib_idx"].iloc[-1] * (1 + now[pref]["pib_qoq"] / 100)
    idx_4 = pib_idx.loc[alvo - pd.DateOffset(years=1)]
    out["nowcast_yoy_sa"] = round(float((idx_alvo / idx_4 - 1) * 100), 2)
    out["focus"] = focus_trimestral_pib(f"{alvo.quarter}/{alvo.year}")

    # 9. CSV longo
    csv = oos.assign(tipo="pseudo_oos")
    csv["trimestre"] = csv["trimestre"].map(lambda d: f"{d.year}T{d.quarter}")
    nowrows = pd.DataFrame([{"trimestre": out["alvo"], "tipo": "nowcast", "modelo": k,
                             "meses_info": m_atual, "pib_qoq_obs": np.nan,
                             "pib_qoq_pred": v["pib_qoq"], "erro": np.nan,
                             "periodo": "pos-COVID"} for k, v in now.items()])
    csv = pd.concat([csv, nowrows])[["trimestre", "tipo", "modelo", "meses_info",
                                     "periodo", "pib_qoq_obs", "pib_qoq_pred", "erro"]]
    nome_csv = f"nowcast_pib_{alvo.year}t{alvo.quarter}.csv"
    csv.round(4).to_csv(f"{args.saida}/{nome_csv}", index=False)
    out["csv"] = nome_csv

    with open(f"{args.saida}/resultados.json", "w") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False, default=str)
    print(json.dumps({k: out[k] for k in ["alvo", "m_atual", "meses_disp",
                                           "nowcast", "modelo_preferido",
                                           "nowcast_yoy_sa", "focus"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

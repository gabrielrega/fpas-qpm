"""Câmbio, Fase 7A do roadmap: cinco testes fora da amostra (ADRs 0059 a 0063).

* **fundamentos**: BEER com os fundamentos parados (em uso), realizados (teto
  do ganho) e projetados, um a um e juntos (ADR 0059);
* **multilateral**: BEER no câmbio efetivo real do BCB, com ponte para o
  bilateral pelo câmbio efetivo real dos EUA parado (ADR 0060);
* **combinação**: pesos pelo inverso do erro quadrático contra a média
  simples (ADR 0061);
* **risco**: EMBI+ Brasil na correção de erros e nos fundamentos, e contra o
  risco doméstico do BVAR (ADR 0062);
* **filtro**: o BEER como medida ruidosa de ``L_Z_BAR`` no filtro do QPM
  (ADR 0063).

Origens trimestrais desde 2012T4, com o BEER reestimado em cada uma. Os
fundamentos projetados usam a projeção do próprio QPM na origem (sem casa
histórica, é a aproximação disponível) e, como alternativa, a Selic e o IPCA
do Focus da época. Dados finais, sem vintages; parâmetros do QPM estimados com
a amostra toda.

Uso: ``python -m analises.teste_cambio_7a [--testes fundamentos multilateral ...]``
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fpas import avaliacao as fav
from fpas import dados as fdados
from qpm import modelo as M
from qpm import motor, rodada
from satelites.cambio import cambio_modelo as cm
from satelites.cambio import projecao as pj
from satelites.curva import curva_modelo as cv

from . import teste_borda as TB
from . import teste_curva_is as T
from . import teste_estimacao as TE
from . import teste_inflacao as TI

H = pj.H
"""Horizonte máximo, trimestres."""

HS = (1, 2, 4, 8)
"""Horizontes mostrados."""

EMBI = "JPM366_EMBI366"
"""EMBI+ Brasil no Ipeadata (pontos-base, diário); a série acaba em 30/07/2024."""

FIM_EMBI = "2024Q2"
"""Último trimestre completo com EMBI+."""

FILTRO = {"atual": None, "ruido_12": (12.0, 0.0), "ruido_6": (6.0, 0.0), "ruido_3": (3.0, 0.0),
          "persistente_6": (6.0, 0.9), "persistente_3": (3.0, 0.9)}
"""Medida do BEER no filtro: desvio do choque (100·log) e persistência do erro de medida."""


def _q(o, n):
    return pd.period_range(o + 1, periods=n, freq="Q")


def _logtri(s, como="mean"):
    return 100 * np.log(pj._tri(s, como))


def carregar():
    """Base, fundamentos e séries dos testes.

    Returns
    -------
    dict
        ``base`` (vintage mais recente), ``F`` (`projecao.fundamentos`),
        ``d`` (`projecao.coleta`), ``ptax`` (diária), ``fat`` (curva
        prefixada), ``tc`` (transações correntes em 4 trimestres, % do PIB),
        ``zm`` (câmbio efetivo real do BCB, 100·log, + = depreciação),
        ``embi`` (média do trimestre, p.p.) e ``origens``.
    """
    _, base = T.ler_base()
    d = pj.coleta()
    F = pj.fundamentos(d, base)
    ptax, _ = fdados.com_copia("sgs_1", lambda: fdados.sgs_janelas(1, "2007-11-02"), "BCB SGS 1")
    tc = 100 * pj._tri(fdados.serie_sgs(22701)[0], "sum").rolling(4).sum() / pj._tri(d["pib_usd"].rolling(12).sum(), "last")
    embi = pj._tri(fdados.serie_ipeadata(EMBI)[0]).loc[:FIM_EMBI] / 100
    return {"base": base, "F": F, "d": d, "ptax": ptax, "fat": cv.ajustar(d["td"], ("LTN", "NTN-F")), "tc": tc,
            "zm": _logtri(fdados.serie_sgs(11752)[0]).reindex(F.index), "embi": embi.reindex(F.index),
            "origens": list(pd.period_range(pj.INICIO_OOS, F.index.max() - 1, freq="Q"))}


def focus_por_trimestre():
    """Medianas anuais da Selic e do IPCA no Focus, no último dia de cada trimestre.

    Returns
    -------
    pandas.DataFrame
        ``trimestre``, ``Indicador``, ``ano`` e ``Mediana`` (%), com cópia em
        ``dados/cache/focus_selic_ipca_tri.csv``.
    """
    arq = fdados.CACHE / "focus_selic_ipca_tri.csv"
    try:
        L = [fdados.olinda("ExpectativasMercadoAnuais", f"Indicador eq '{i}' and baseCalculo eq 0 and Data ge '2010-01-01'",
                           "Indicador,Data,DataReferencia,Mediana") for i in ("Selic", "IPCA")]
        s = pd.concat(L)
        s["Data"] = pd.to_datetime(s["Data"])
        s["trimestre"] = s["Data"].dt.to_period("Q").astype(str)
        s = s[s["Data"] == s.groupby(["Indicador", "trimestre"])["Data"].transform("max")]
        s["ano"] = s["DataReferencia"].astype(int)
        s = s.groupby(["trimestre", "Indicador", "ano"], as_index=False)["Mediana"].median()
        s.to_csv(arq, index=False)
    except Exception:  # noqa: BLE001 - sem rede, usa a cópia
        s = pd.read_csv(arq)
    return s


def macro_qpm(base, origens, n=H):
    """Premissas dos fundamentos pela projeção do QPM em cada origem.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    origens : list of pandas.Period
        Origens (só com o que se sabia no fim do trimestre, sem borda).
    n : int
        Trimestres.

    Returns
    -------
    dict
        Origem → DataFrame de `projecao.fundamentos_projetados`.
    """
    sol = motor.resolver(motor.ler_modelo())
    m, out = sol.modelo, {}
    for o in origens:
        xs = rodada.filtrar(sol, base.loc[:o], None)["xs"]
        X = pd.DataFrame(motor.projetar(sol, xs[-1], n + 4)[0], index=_q(o, n + 4), columns=m.variaveis)
        out[o] = pd.DataFrame({"RS": X["RS"], "PI12": X["E12"], "RS_RW": X["RS_RW"], "PI12_RW": X["D4L_CPI_RW"].shift(-4),
                               "DLA_GDP": X["DLA_GDP"], "DLA_CPI_RW": X["DLA_CPI_RW"]}).iloc[:n]
    return out


def com_focus(macro, o, focus, base):
    """Troca a Selic e a inflação esperada do QPM pelas do Focus da época.

    Parameters
    ----------
    macro : pandas.DataFrame
        Saída de `macro_qpm` na origem.
    o : pandas.Period
        Origem.
    focus : pandas.DataFrame
        Saída de `focus_por_trimestre`.
    base : pandas.DataFrame
        Base trimestral (Selic observada, taxa contínua).

    Returns
    -------
    pandas.DataFrame
        Cópia com ``RS`` (fim de ano, interpolada) e ``PI12`` do Focus.
    """
    s = focus[focus["trimestre"] == str(o)]
    se, ip = (s[s["Indicador"] == i].set_index("ano")["Mediana"] for i in ("Selic", "IPCA"))
    fins = [a for a in se.index if pd.Period(f"{a}Q4", "Q") > o]
    x = [o.ordinal] + [pd.Period(f"{a}Q4", "Q").ordinal for a in fins]
    y = [float(np.expm1(base["RS"].loc[o] / 100) * 100)] + [float(se[a]) for a in fins]
    out = macro.copy()
    out["RS"] = 100 * np.log1p(np.interp([q.ordinal for q in macro.index], x, y) / 100)
    out["PI12"] = [100 * np.log1p(np.mean([ip.get((q + k).year, ip.iloc[-1]) for k in range(1, 5)]) / 100) for q in macro.index]
    return out


def erros(D, focus=None):
    """Erros das opções e das variantes do BEER em cada origem.

    Parameters
    ----------
    D : dict
        Saída de `carregar`.
    focus : pandas.DataFrame, optional
        Saída de `focus_por_trimestre`; sem ela, não há variante com o Focus.

    Returns
    -------
    dict
        Variante → matriz (origens × `H`) de erros do log da PTAX média
        (previsto − realizado, 100·log). ``cambio_real_parado`` é o passeio
        aleatório do câmbio real (só o diferencial de inflação esperada).
    """
    F, d = D["F"], D["d"]
    lp = 100 * np.log(D["ptax"].dropna())
    us = {p: d[k] for k, p in pj.PRAZOS_US.items()}
    G = F.assign(z=D["zm"] - D["zm"].mean())
    macro = macro_qpm(D["base"], D["origens"])
    E = {}
    for i, o in enumerate(D["origens"]):
        fim = o.end_time.normalize()
        ls0, d0 = pj._ultimo(lp, fim)
        aj, am = pj.ajustar_beer(F, ate=o), pj.ajustar_beer(G, ate=o)
        c = pj.caminhos(F, aj, o, ls0, d0, D["fat"].loc[:o.asfreq("M", "end")].iloc[-1], {p: pj._ultimo(s, fim)[0] for p, s in us.items()})
        infl = float(F["dpi"].loc[o]) * c["tau"]
        V = {k: c[k] for k in pj.OPCOES}
        V["cambio_real_parado"] = ls0 + infl
        tend = pj.tendencias(d, o)
        proj = lambda mac, q: pj.beer_dos_fundamentos(aj, pj.fundamentos_projetados(F, o, mac, float(D["tc"].loc[:o].iloc[-1]), *tend, q)).values[:H]
        eq = {"realizados": pj.beer_dos_fundamentos(aj, F).reindex(pd.period_range(o, periods=H, freq="Q")).ffill().values}
        for nome, q in (("so_produtividade", ["prod"]), ("so_ativos", ["nfa"]), ("so_juro", ["rdif"]), ("juro_e_ativos", ["rdif", "nfa"]),
                        ("projetados", ["prod", "nfa", "rdif"])):
            eq[nome] = proj(macro[o], q)
        if focus is not None:
            eq["juro_focus"] = proj(com_focus(macro[o], o, focus, D["base"]), ["rdif"])
        dz = lambda P: float(P["z"].diff().loc[o])
        for nome, b in eq.items():
            V[nome] = ls0 + pj.trajetoria_beer(aj, c["z0"], b, dz(F), H) - c["z0"] + infl
        zz = float(G["z"].loc[o]) + ls0 - float(F["ls"].loc[o])
        V["multilateral"] = ls0 + pj.trajetoria_beer(am, zz, float(am["beer"].loc[o]), dz(G), H) - zz + infl
        real = F["ls"].reindex(c["trimestres"]).values
        for k, v in V.items():
            E.setdefault(k, np.full((len(D["origens"]), H), np.nan))[i] = v - real
    return E


def tabela(E, ref, nomes=None, hs=HS, ini=0):
    """RMSE por horizonte e p de Diebold-Mariano contra uma referência.

    Parameters
    ----------
    E : dict
        Saída de `erros`.
    ref : str
        Referência.
    nomes : sequence of str, optional
        Variantes (padrão: todas).
    hs : sequence of int
        Horizontes.
    ini : int, default 0
        Primeira origem usada (posição).

    Returns
    -------
    pandas.DataFrame
        Colunas ``rmse_h`` e ``p_h``.
    """
    L = {}
    for k in nomes or E:
        l = {}
        for h in hs:
            e = E[k][ini:, h - 1]
            dm = None if k == ref else fav.diebold_mariano(e, E[ref][ini:, h - 1], h)
            l[f"rmse_{h}"], l[f"p_{h}"] = fav.metricas(e)["rmse"], np.nan if dm is None else dm["p"]
        L[k] = l
    return pd.DataFrame(L).T


def combinar(E, chaves=("passeio", "termo", "beer"), janela=20, minimo=8, por_horizonte=True):
    """Combinação com pesos pelo inverso do erro quadrático, em tempo real.

    Em cada origem, só usa erros de alvos já conhecidos; sem `minimo` erros, a
    média é simples.

    Parameters
    ----------
    E : dict
        Saída de `erros`.
    chaves : sequence of str
        Opções combinadas.
    janela, minimo : int
        Origens na janela móvel e mínimo para estimar os pesos.
    por_horizonte : bool, default True
        Pesos por horizonte; senão, um só conjunto, pela média dos horizontes.

    Returns
    -------
    erros : numpy.ndarray
        Origens × `H`, 100·log.
    pesos : numpy.ndarray
        Origens × `H` × opções.
    """
    P = np.stack([E[k] for k in chaves])
    n, k = P.shape[1], len(chaves)
    W = np.full((n, H, k), 1.0 / k)
    for i in range(n):
        inv = {}
        for h in range(H):
            j = np.arange(max(0, i - h - janela), max(0, i - h))     # alvo j + h + 1 ≤ i
            if len(j) >= minimo:
                mse = np.nanmean(P[:, j, h] ** 2, axis=1)
                inv[h] = (1 / mse) / (1 / mse).sum()
        for h in range(H):
            if por_horizonte and h in inv:
                W[i, h] = inv[h]
            elif not por_horizonte and inv:
                W[i, h] = np.mean(list(inv.values()), axis=0)
    return np.einsum("koh,ohk->oh", P, W), W


def risco(D):
    """EMBI+ na correção de erros, como fundamento e contra o BVAR.

    Parameters
    ----------
    D : dict
        Saída de `carregar`.

    Returns
    -------
    dict
        ``ecm``: regressões da variação do câmbio real (coeficiente, t e R²
        ajustado); ``oos``: `tabela` do câmbio real até 2024T1; ``adf``: sem e
        com o EMBI+ entre os fundamentos; ``diario``: correlação de cada
        choque do BVAR com a variação diária do EMBI+; ``trimestral``:
        correlações entre a contribuição do risco doméstico ao juro de 10
        anos, o EMBI+ e o prêmio de risco do QPM.
    """
    F, em = D["F"], D["embi"]
    fim = pd.Period(FIM_EMBI, "Q")
    F5 = F.assign(embi=em)
    aj = pj.ajustar_beer(F, ate=fim)
    dev = em - em.rolling(12, min_periods=4).mean()

    def ecm(a, ate, extra=None):
        z = F["z"].loc[:ate]
        X = pd.concat([(z - a["beer"]).shift(1).rename("gap"), z.diff().shift(1).rename("dz1")], axis=1)
        if extra is not None:
            X = X.assign(risco=extra)
        return sm.OLS(z.diff(), sm.add_constant(X), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 4})

    regs = {"sem": ecm(aj, fim).rsquared_adj}
    for nome, x in (("variacao_no_trimestre", em.diff()), ("variacao_defasada", em.diff().shift(1)), ("desvio_defasado", dev.shift(1))):
        r = ecm(aj, fim, x)
        regs[nome] = (float(r.params["risco"]), float(r.tvalues["risco"]), float(r.rsquared_adj))

    def cinco(ate):
        pj.FUNDAMENTOS["embi"] = "EMBI+"
        try:
            return pj.ajustar_beer(F5, ate=ate)
        finally:
            pj.FUNDAMENTOS.pop("embi")

    origens = [o for o in D["origens"] if o < fim]
    E = {k: np.full((len(origens), H), np.nan) for k in ("beer", "ecm_com_embi", "beer_com_embi")}
    for i, o in enumerate(origens):
        a, a5 = pj.ajustar_beer(F, ate=o), cinco(o)
        z0, dz1, real = float(F["z"].loc[o]), float(F["z"].diff().loc[o]), F["z"].reindex(_q(o, H)).values
        E["beer"][i] = pj.trajetoria_beer(a, z0, float(a["beer"].loc[o]), dz1, H) - real
        E["beer_com_embi"][i] = pj.trajetoria_beer(a5, z0, float(a5["beer"].loc[o]), dz1, H) - real
        r = ecm(a, o, dev.shift(1))
        rho = float(np.clip(dev.loc[:o].dropna().autocorr(1), 0, 0.95))
        z, dz, tr = z0, dz1, []
        for h in range(H):
            dz = r.params["gap"] * (z - float(a["beer"].loc[o])) + r.params["dz1"] * dz + r.params["risco"] * float(dev.loc[o]) * rho**h
            z += dz
            tr.append(z)
        E["ecm_com_embi"][i] = np.array(tr) - real

    pn = cm.painel(cm.coleta())
    b = cm.estimar(pn, draws=300)
    ch = pd.DataFrame(b["choques"], index=b["datas"], columns=list(cm.CHOQUES))
    diario = fdados.serie_ipeadata(EMBI)[0]
    de = diario.reindex(ch.index).ffill().diff().loc[:diario.index.max()]
    iv, ic = list(cm.VARIAVEIS).index("br10y"), list(cm.CHOQUES).index("risco_dom")
    bv = pd.Series(b["hd"][:, iv, ic], index=b["datas"])
    sol = motor.resolver(motor.ler_modelo())
    prem = pd.Series(rodada.filtrar(sol, D["base"], None)["xs"][:, sol.modelo.idx("PREM")], index=D["base"].index)
    q = pd.concat([bv.groupby(bv.index.to_period("Q")).sum().rename("bvar"), pj._tri(diario, "last").diff().rename("embi"),
                   prem.diff().rename("premio"), prem.diff().shift(-1).rename("premio_seguinte")], axis=1).loc["2009Q1":FIM_EMBI].dropna()
    return {"ecm": regs, "oos": tabela(E, "beer"), "adf": (aj["adf"], cinco(fim)["adf"]),
            "diario": {c: round(float(ch[c].corr(de)), 3) for c in ch}, "trimestral": q.corr().round(2)}


def _resolver(medida):
    """Solução do QPM com a equação de medida do BEER, sem alterar `qpm.modelo`."""
    E0, C0, P0 = list(M.EQUACOES), dict(M.CHOQUES), dict(M.PARAMETROS)
    try:
        if medida:
            M.EQUACOES.extend(["BEER = L_Z_BAR + W_BEER", "W_BEER = rho_beer*W_BEER{-1} + SHK_BEER"])
            M.CHOQUES["SHK_BEER"], M.PARAMETROS["rho_beer"] = medida
        return motor.resolver(motor.ler_modelo()), dict(M.CHOQUES)
    finally:
        M.EQUACOES[:] = E0
        for atual, antes in ((M.CHOQUES, C0), (M.PARAMETROS, P0)):
            atual.clear()
            atual.update(antes)


def filtro(D, variantes=None, borda="dezembro", hs=(1, 4, 8)):
    """O BEER como medida ruidosa do câmbio real de equilíbrio no filtro.

    Parameters
    ----------
    D : dict
        Saída de `carregar`.
    variantes : sequence of str, optional
        Nomes de `FILTRO` (``"atual"`` sempre entra).
    borda : str, default "dezembro"
        Borda (`analises.teste_borda.linhas_borda`).
    hs : sequence of int
        Horizontes.

    Returns
    -------
    pandas.DataFrame
        Por variante: ``revisao`` (RMS do hiato do câmbio real na hora contra
        o final, %) e, por variável (``s``, 100·log do câmbio; ``ipca``;
        ``selic``; ``pib``) e horizonte, RMSE e p contra ``atual``.
    """
    B, F, covid = D["base"], D["F"], set(T.COVID)
    origens = [o for o in pd.period_range("2012Q4", "2025Q3", freq="Q") if o in B.index and o not in covid]
    real = TI.realizados(B)
    real["pib"], real["s"] = B["L_GDP"] - B["L_GDP"].shift(4), 100 * np.log(B["PTAX"])
    beers = {o: pj.ajustar_beer(F, ate=o)["beer"].loc[:o] for o in origens + [F.index.max()]}
    P, lin = {}, {}
    for n in ["atual"] + [v for v in (variantes or FILTRO) if v != "atual"]:
        sol, dp = _resolver(FILTRO[n])
        m = sol.modelo
        obs = list(M.OBSERVAVEIS) + (["BEER"] if FILTRO[n] else [])
        filtrar = lambda h, o, b: rodada.filtrar(sol, h.assign(BEER=beers[o].reindex(h.index)), b, desvios=dp, observaveis=obs)
        reg, hora = [], []
        for o in origens:
            t = B.index.get_loc(o)
            f = filtrar(B.iloc[: t + 1], o, TB.linhas_borda(B, t, borda))
            X, _ = motor.projetar(sol, f["xs"][-1], max(hs), borda=f["borda"] if len(f["borda"]) else None)
            hora.append(f["xs"][-1, m.idx("L_Z_GAP")])
            for h in hs:
                if t + h < len(B):
                    x = X[h - 1]
                    reg.append({"h": h, "alvo": B.index[t + h], "ipca": np.expm1(x[m.idx("D4L_CPI")] / 100) * 100,
                                "selic": np.expm1(x[m.idx("RS")] / 100) * 100, "pib": x[m.idx("D4L_GDP")], "s": x[m.idx("L_S")]})
        fim = pd.Series(filtrar(B, F.index.max(), None)["xs"][:, m.idx("L_Z_GAP")], index=B.index)
        P[n] = pd.DataFrame(reg)
        lin[n] = {"revisao": float(np.sqrt(np.mean((np.array(hora) - fim.reindex(origens).values) ** 2)))}
        for var in ("s", "ipca", "selic", "pib"):
            for h in hs:
                e0, e = (TE.erros_por_alvo(P[k], real, var, var, h) for k in ("atual", n))
                e0 = e0[~e0.index.isin(covid)]
                e = e.reindex(e0.index)
                dm = None if n == "atual" else fav.diebold_mariano(e.values, e0.values, h)
                lin[n][f"{var}_{h}"] = float(np.sqrt(np.mean(e**2)))
                lin[n][f"p_{var}_{h}"] = np.nan if dm is None else dm["p"]
    return pd.DataFrame(lin).T


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_cambio_7a``.

    Parameters
    ----------
    argv : list of str, optional
        ``--testes``: quais rodar (padrão: todos).
    """
    nomes = ["fundamentos", "multilateral", "combinacao", "risco", "filtro"]
    ap = argparse.ArgumentParser()
    ap.add_argument("--testes", nargs="+", choices=nomes, default=nomes)
    a = ap.parse_args(argv)
    D = carregar()
    pd.set_option("display.width", 200)
    if set(a.testes) & {"fundamentos", "multilateral", "combinacao"}:
        E = erros(D, focus_por_trimestre() if "fundamentos" in a.testes else None)
    if "fundamentos" in a.testes:
        print("\nFundamentos do BEER (p contra o BEER parado)")
        print(tabela(E, "beer", [k for k in E if k not in ("multilateral", "termo", "comb")]).round(2).to_string())
    if "multilateral" in a.testes:
        G = D["F"].assign(z=D["zm"] - D["zm"].mean())
        ponte = D["zm"] + _logtri(fdados.serie_fred("RBUSBIS")[0]).reindex(D["F"].index) - D["F"]["z"]
        print("\nADF: bilateral", round(pj.ajustar_beer(D["F"])["adf"], 2), "multilateral", round(pj.ajustar_beer(G)["adf"], 2),
              "| desvio-padrão da ponte", round(float(ponte.std()), 1))
        print(tabela(E, "beer", ["beer", "multilateral"]).round(2).to_string())
    if "combinacao" in a.testes:
        C = {"media_simples": E["comb"], "pesos_por_horizonte": combinar(E)[0], "pesos_unicos": combinar(E, por_horizonte=False)[0],
             "pesos_janela_40": combinar(E, janela=40)[0],
             "simples_com_multilateral": (E["passeio"] + E["termo"] + E["multilateral"]) / 3,
             "simples_com_real_parado": (E["passeio"] + E["termo"] + E["beer"] + E["cambio_real_parado"]) / 4}
        for ini, rot in ((0, "todas as origens"), (16, "origens com pesos estimados em todos os horizontes")):
            print(f"\nCombinação, {rot} (p contra a média simples)")
            print(tabela(C, "media_simples", ini=ini).round(2).to_string())
    if "risco" in a.testes:
        r = risco(D)
        print("\nRisco-país:", r["ecm"], "\nADF sem e com EMBI+", r["adf"], "\nBVAR × ΔEMBI+ diário", r["diario"])
        print(r["trimestral"].to_string())
        print(r["oos"].round(2).to_string())
    if "filtro" in a.testes:
        print("\nBEER no filtro (p contra o modelo em uso)")
        print(filtro(D).round(2).T.to_string())


if __name__ == "__main__":
    main()

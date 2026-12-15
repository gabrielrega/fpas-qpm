"""Modelo do satélite de câmbio: BVAR diário com restrições de sinal.

Reprodução em Python do projeto ``brl-decomp`` (Evans e Gomez, 2026, FMI
WP/26/249, *Decomposing Brazil's Exchange Rate Movements: Global vs. Domestic
Drivers*). Seis variáveis diárias, em variação: juro de 10 anos do Brasil
(p.p.), BRL/USD (%, + = apreciação do real), S&P 500 (%), Treasury de 10
anos (p.p.), Ibovespa (%) e termos de troca (%, cesta de futuros de
commodities). Seis choques identificados por sinais no impacto
(`CHOQUES`): risco doméstico, política monetária doméstica, política
monetária dos EUA, notícias macro dos EUA, risco global e termos de troca.

- BVAR conjugado Normal-Inversa-Wishart com priori Minnesota por observações
  artificiais (Bańbura, Giannone e Reichlin, 2010), média zero (as variáveis
  estão em diferenças), 4 defasagens.
- Restrições de sinal (Rubio-Ramírez, Waggoner e Zha, 2010; Arias,
  Rubio-Ramírez e Waggoner, 2018): para cada sorteio de (B, Σ), sorteia-se
  Q ortogonal (Haar) e aceita-se ``P = chol(Σ)·Q`` se as colunas, a menos de
  sinal e permutação, satisfazem a tabela.
- Decomposição histórica: contribuição de cada choque = convolução da série
  de choques estruturais com a resposta ao impulso truncada em `H_HD` dias; o
  "drift" é o resíduo (constante e condições iniciais).

Fontes: PTAX (BCB SGS 1), Treasury de 10 anos (FRED DGS10), S&P 500,
Ibovespa e futuros de commodities (Yahoo Finance, fonte liberada para este
satélite) e curva prefixada do Tesouro Direto (juro de 10 anos).
"""
from __future__ import annotations

import io
import urllib.request

import numpy as np
import pandas as pd

from fpas import dados as D

VARIAVEIS = {"br10y": "Juro 10 anos Brasil (p.p.)", "brl": "BRL/USD (%, + = apreciação)", "sp500": "S&P 500 (%)",
             "us10y": "Treasury 10 anos (p.p.)", "ibov": "Ibovespa (%)", "tot": "Termos de troca (%)"}
"""Variáveis do VAR, na ordem das linhas da tabela de sinais."""

CHOQUES = {
    "risco_dom": {"rotulo": "Risco doméstico", "br10y": 1, "brl": -1, "ibov": -1},
    "mp_dom": {"rotulo": "Política monetária doméstica", "br10y": 1, "brl": 1, "ibov": -1},
    "mp_eua": {"rotulo": "Política monetária dos EUA", "brl": -1, "sp500": -1, "us10y": 1},
    "macro_eua": {"rotulo": "Notícias macro dos EUA", "brl": -1, "sp500": 1, "us10y": 1},
    "risco_global": {"rotulo": "Risco global", "br10y": 1, "brl": -1, "sp500": -1, "us10y": -1, "ibov": -1},
    "tot": {"rotulo": "Termos de troca", "tot": 1},
}
"""Choques e sinais no impacto (Tabela 1 do paper): +1, −1 ou sem restrição."""

DOMESTICOS = ["risco_dom", "mp_dom"]
"""Choques domésticos; os demais são globais."""

INICIO = "2008-01-01"
"""Início da amostra (como no paper)."""
DEFASAGENS = 4
"""Defasagens do VAR (dias úteis)."""
LAMBDA = 0.2
"""Aperto geral da priori Minnesota."""
H_HD = 60
"""Horizonte da resposta ao impulso na decomposição histórica (dias)."""
DRAWS = 1000
"""Sorteios aceitos da posterior."""
MAX_TENTATIVAS = 5000
"""Rotações tentadas por sorteio de (B, Σ) antes de sortear outro."""
SEMENTE = 20261123
"""Semente do gerador (a mesma do brl-decomp)."""

CESTA = {
    "exportacao": {"BZ=F": 0.27, "ZS=F": 0.26, "TIO=F": 0.18, "SB=F": 0.10, "KC=F": 0.07, "LE=F": 0.06, "ZC=F": 0.04, "CT=F": 0.02},
    "importacao": {"HO=F": 0.55, "BZ=F": 0.20, "NG=F": 0.15, "ZW=F": 0.10},
}
"""Cesta de termos de troca: futuros no Yahoo, pesos aproximados na pauta (Comex Stat, 2022–24)."""
LIMITE_SALTO = 0.25
"""Variação diária de log acima disso num futuro é rolagem de contrato e vira zero."""

URL_TESOURO = ("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/"
               "resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv")
"""Preços e taxas históricos do Tesouro Direto (Tesouro Transparente)."""


# --------------------------------------------------------------------- dados
def juro_10a_tesouro(maturidade=10.0, tol=3.0):
    """Juro prefixado de 10 anos pela curva do Tesouro Direto.

    Interpola linearmente as taxas dos prefixados (com e sem cupom) no prazo
    `maturidade`; extrapola horizontalmente até `tol` anos além do vértice
    mais longo.

    Parameters
    ----------
    maturidade : float, default 10.0
        Prazo, em anos.
    tol : float, default 3.0
        Extrapolação máxima, em anos.

    Returns
    -------
    pandas.Series
        Taxa diária, % a.a.
    """
    req = urllib.request.Request(URL_TESOURO, headers={"User-Agent": D.NAVEGADOR})
    with urllib.request.urlopen(req, timeout=300) as r:
        bruto = r.read()
    x = pd.read_csv(io.BytesIO(bruto), sep=";", decimal=",", encoding="latin-1")
    x.columns = ["tipo", "venc", "data", "tx_compra", "tx_venda", "pu_compra", "pu_venda", "pu_base"]
    x = x[x["tipo"].isin(["Tesouro Prefixado", "Tesouro Prefixado com Juros Semestrais"])].copy()
    x["venc"] = pd.to_datetime(x["venc"], format="%d/%m/%Y")
    x["data"] = pd.to_datetime(x["data"], format="%d/%m/%Y")
    x["taxa"] = np.where(x["tx_compra"] > 0, x["tx_compra"], np.where(x["tx_venda"] > 0, x["tx_venda"], np.nan))
    x = x[x["taxa"] >= 1]
    x["prazo"] = (x["venc"] - x["data"]).dt.days / 365.25
    x = x[x["prazo"] > 0.05]
    out = {}
    for d, g in x.groupby("data"):
        g = g.groupby("prazo")["taxa"].mean().sort_index()
        if len(g) < 2 or g.index.min() > maturidade:
            continue
        if g.index.max() < maturidade:
            if g.index.max() >= maturidade - tol:
                out[d] = float(g.iloc[-1])
            continue
        out[d] = float(np.interp(maturidade, g.index.values, g.values))
    s = pd.Series(out, name="valor").sort_index()
    s.index.name = "data"
    return s


def coleta(inicio=INICIO):
    """Baixa as séries diárias (com cópia local, `fpas.dados`).

    Parameters
    ----------
    inicio : str, default `INICIO`
        Início da amostra (a coleta começa 60 dias antes).

    Returns
    -------
    dict
        ``ptax``, ``us10y``, ``br10y``, ``sp500``, ``ibov`` (Series diárias,
        nos níveis), ``commod`` (dict de Series, preços dos futuros) e
        ``fontes``.
    """
    ini = (pd.Timestamp(inicio) - pd.Timedelta(days=60)).strftime("%Y-%m-%d")
    out, fontes = {}, {}
    out["ptax"], fontes["PTAX"] = D.com_copia("sgs_1", lambda: D.sgs_janelas(1, ini), "BCB SGS 1")
    out["us10y"], fontes["Treasury 10 anos"] = D.serie_fred("DGS10")
    out["br10y"], fontes["Juro 10 anos Brasil"] = D.com_copia("tesouro_pre10", juro_10a_tesouro, "Tesouro Direto (prefixados)")
    out["sp500"], fontes["S&P 500"] = D.serie_yahoo("^GSPC", ini)
    out["ibov"], fontes["Ibovespa"] = D.serie_yahoo("^BVSP", ini)
    tick = sorted(set(CESTA["exportacao"]) | set(CESTA["importacao"]))
    out["commod"] = {}
    for t in tick:
        try:
            out["commod"][t], fontes[t] = D.serie_yahoo(t, ini)
        except Exception as e:  # noqa: BLE001 - a cesta renormaliza os pesos sem o ativo
            fontes[t] = f"indisponível ({e})"
    out["fontes"] = fontes
    return out


def _locf(s: pd.Series, cal: pd.DatetimeIndex):
    s = s.dropna().sort_index()
    return s.reindex(s.index.union(cal)).ffill().reindex(cal)


def termos_de_troca(commod: dict, cal: pd.DatetimeIndex, cesta=CESTA, limite=LIMITE_SALTO):
    """Variação diária dos termos de troca pela cesta de futuros.

    ``dlog(ToT) = Σ w_x·dlog P_x − Σ w_m·dlog P_m``, com os pesos
    renormalizados entre os ativos com dado em cada dia.

    Parameters
    ----------
    commod : dict of pandas.Series
        Preços diários dos futuros.
    cal : pandas.DatetimeIndex
        Calendário.
    cesta : dict, default `CESTA`
        Pesos de exportação e importação.
    limite : float, default `LIMITE_SALTO`
        Saltos de log maiores que isso (rolagem de contrato) viram zero.

    Returns
    -------
    numpy.ndarray
        Variação diária, %.
    """
    def lado(pesos):
        num = np.zeros(len(cal)); den = np.zeros(len(cal))
        for t, w in pesos.items():
            if t not in commod:
                continue
            lv = _locf(commod[t], cal).to_numpy(float)
            dl = np.r_[np.nan, np.diff(np.log(lv))]
            dl[np.abs(dl) > limite] = 0.0
            ok = np.isfinite(dl)
            num[ok] += w * dl[ok]; den[ok] += w
        return num / np.maximum(den, 1e-12)
    return 100 * (lado(cesta["exportacao"]) - lado(cesta["importacao"]))


def painel(dados: dict, inicio=INICIO):
    """Painel diário das seis variáveis, em variação.

    Calendário: união dos dias da PTAX e do Treasury; níveis levados ao
    calendário pelo último valor (LOCF).

    Parameters
    ----------
    dados : dict
        Saída de `coleta`.
    inicio : str, default `INICIO`
        Início da amostra.

    Returns
    -------
    pandas.DataFrame
        Índice diário, colunas `VARIAVEIS`, sem linhas incompletas; ``brl`` =
        −100·dlog(R$/US$) (+ = apreciação), ``sp500`` e ``ibov`` em 100·dlog,
        juros em diferença (p.p.), ``tot`` de `termos_de_troca`.
    """
    cal = pd.DatetimeIndex(sorted(set(dados["ptax"].index) | set(dados["us10y"].index)))
    cal = cal[cal >= pd.Timestamp(inicio) - pd.Timedelta(days=10)]
    nv = pd.DataFrame({k: _locf(dados[k], cal) for k in ["br10y", "ptax", "sp500", "us10y", "ibov"]}, index=cal)
    p = pd.DataFrame(index=cal)
    p["br10y"] = nv["br10y"].diff()
    p["brl"] = -100 * np.log(nv["ptax"]).diff()
    p["sp500"] = 100 * np.log(nv["sp500"]).diff()
    p["us10y"] = nv["us10y"].diff()
    p["ibov"] = 100 * np.log(nv["ibov"]).diff()
    p["tot"] = termos_de_troca(dados["commod"], cal)
    p = p[p.index >= pd.Timestamp(inicio)].dropna()
    return p[list(VARIAVEIS)]


# ----------------------------------------------------------------- estimação
def matriz_sinais(variaveis=VARIAVEIS, choques=CHOQUES):
    """Tabela de sinais N × N (linhas: variáveis; colunas: choques; NaN = livre).

    Parameters
    ----------
    variaveis : dict, default `VARIAVEIS`
    choques : dict, default `CHOQUES`

    Returns
    -------
    numpy.ndarray
    """
    S = np.full((len(variaveis), len(choques)), np.nan)
    for j, ch in enumerate(choques.values()):
        for i, v in enumerate(variaveis):
            if v in ch:
                S[i, j] = ch[v]
    return S


def montar_X(Y, p):
    """Regressores ``[y(t−1), …, y(t−p), 1]`` de um VAR.

    Parameters
    ----------
    Y : numpy.ndarray
        T × N.
    p : int
        Defasagens.

    Returns
    -------
    numpy.ndarray
        (T − p) × (N·p + 1).
    """
    T = Y.shape[0]
    return np.hstack([Y[p - l:T - l] for l in range(1, p + 1)] + [np.ones((T - p, 1))])


def dummies_minnesota(Y, p, lam=LAMBDA, eps=1e-3):
    """Observações artificiais da priori Minnesota com média zero.

    Parameters
    ----------
    Y : numpy.ndarray
        T × N.
    p : int
        Defasagens.
    lam : float, default `LAMBDA`
        Aperto geral.
    eps : float, default 1e-3
        Precisão da constante (quase difusa).

    Returns
    -------
    Yd, Xd : numpy.ndarray
        Observações artificiais.
    """
    N = Y.shape[1]
    sig = np.zeros(N)
    for i in range(N):
        y = Y[:, i] - Y[:, i].mean()
        b = np.dot(y[:-1], y[1:]) / np.dot(y[:-1], y[:-1])
        sig[i] = np.sqrt(np.mean((y[1:] - b * y[:-1]) ** 2))
    K = N * p + 1
    Yd1 = np.zeros((N * p, N)); Xd1 = np.zeros((N * p, K))
    for l in range(1, p + 1):
        ix = slice((l - 1) * N, l * N)
        Xd1[ix, ix] = np.diag(sig * l / lam)
    Yd2 = np.diag(sig); Xd2 = np.zeros((N, K))
    Yd3 = np.zeros((1, N)); Xd3 = np.zeros((1, K)); Xd3[0, -1] = eps
    return np.vstack([Yd1, Yd2, Yd3]), np.vstack([Xd1, Xd2, Xd3])


def rotacao(rng, N):
    """Matriz ortogonal uniforme (Haar).

    Parameters
    ----------
    rng : numpy.random.Generator
    N : int

    Returns
    -------
    numpy.ndarray
        N × N.
    """
    q, r = np.linalg.qr(rng.standard_normal((N, N)))
    return q * np.sign(np.diag(r))


def casar_colunas(P, S):
    """Reordena e troca o sinal das colunas de `P` para satisfazer `S`.

    Parameters
    ----------
    P : numpy.ndarray
        Impacto candidato N × N (colunas sem ordem).
    S : numpy.ndarray
        Tabela de sinais (`matriz_sinais`).

    Returns
    -------
    numpy.ndarray or None
        `P` com as colunas na ordem dos choques, ou ``None`` se não houver
        atribuição.
    """
    N = P.shape[1]
    sg = np.sign(P)
    compat = np.zeros((N, N), int)          # [coluna, choque]
    for j in range(N):
        r = ~np.isnan(S[:, j]); s = S[r, j]
        bloco = sg[r, :]
        compat[np.all(bloco == s[:, None], axis=0), j] = 1
        compat[np.all(bloco == -s[:, None], axis=0), j] = -1
    if np.any((compat != 0).sum(0) == 0):
        return None
    ordem = np.argsort((compat != 0).sum(0), kind="stable")
    atrib = [-1] * N; usado = [False] * N

    def busca(k):
        if k == N:
            return True
        j = ordem[k]
        for c in np.flatnonzero(compat[:, j]):
            if not usado[c]:
                atrib[j] = c; usado[c] = True
                if busca(k + 1):
                    return True
                usado[c] = False
        return False

    if not busca(0):
        return None
    return P[:, atrib] * np.array([compat[atrib[j], j] for j in range(N)])


def irf(Phi, P, H):
    """Respostas ao impulso estrutural até o horizonte `H`.

    Parameters
    ----------
    Phi : list of numpy.ndarray
        Matrizes de defasagem (N × N), na ordem 1..p.
    P : numpy.ndarray
        Impacto estrutural (N × N).
    H : int
        Horizonte, em dias.

    Returns
    -------
    numpy.ndarray
        N × N × (H + 1): resposta da variável i ao choque j no horizonte h.
    """
    N = P.shape[0]; p = len(Phi)
    Psi = [np.eye(N)]
    for h in range(1, H + 1):
        Psi.append(sum(Psi[h - l] @ Phi[l - 1] for l in range(1, min(h, p) + 1)))
    return np.stack([ps @ P for ps in Psi], axis=2)


def estimar(pn: pd.DataFrame, draws=DRAWS, p=DEFASAGENS, semente=SEMENTE, janelas=None, H=H_HD):
    """Estima o BVAR, identifica os choques e decompõe a história.

    Parameters
    ----------
    pn : pandas.DataFrame
        Painel diário (`painel`).
    draws : int, default `DRAWS`
        Sorteios aceitos.
    p : int, default `DEFASAGENS`
        Defasagens.
    semente : int, default `SEMENTE`
        Semente.
    janelas : dict, optional
        ``{nome: (inicio, fim)}``: para cada janela (início exclusivo, fim
        inclusivo), guarda a contribuição acumulada de cada choque ao BRL e
        ao juro de 10 anos em cada sorteio, para as faixas de 90%.
    H : int, default `H_HD`
        Horizonte da decomposição, em dias.

    Returns
    -------
    dict
        ``datas``; ``Y`` (T × N, variações); ``hd`` (T × N × N, contribuição
        média de cada choque a cada variável, nas unidades das variações);
        ``drift`` (T × N); ``choques`` (T × N, choques estruturais médios);
        ``irf`` (N × N × 4, mediana das respostas no impacto e nos 3 dias
        seguintes); ``aceitacao`` (fração das rotações aceitas) e
        ``janelas`` (``{nome: {var: draws × N}}``).
    """
    rng = np.random.default_rng(semente)
    S = matriz_sinais()
    Y = pn.to_numpy(float); N = Y.shape[1]
    X = montar_X(Y, p); Yt = Y[p:]
    Tn = Yt.shape[0]
    datas = pn.index[p:]
    Yd, Xd = dummies_minnesota(Y, p)
    Ys = np.vstack([Yt, Yd]); Xs = np.vstack([X, Xd])
    XtX_inv = np.linalg.inv(Xs.T @ Xs)
    Bhat = XtX_inv @ Xs.T @ Ys
    E_hat = Ys - Xs @ Bhat
    Shat = E_hat.T @ E_hat
    nu = Ys.shape[0] - Xs.shape[1]
    L_xx = np.linalg.cholesky(XtX_inv)
    Shat_inv = np.linalg.inv(Shat)
    from scipy.stats import wishart
    iv = {k: ((datas > pd.Timestamp(a)) & (datas <= pd.Timestamp(b))) for k, (a, b) in (janelas or {}).items()}
    jd = {k: {v: np.zeros((draws, N)) for v in ("brl", "br10y")} for k in iv}
    ib = {v: list(VARIAVEIS).index(v) for v in ("brl", "br10y")}
    hd_soma = np.zeros((Tn, N, N)); u_soma = np.zeros((Tn, N))
    irf_list = []
    k = tent = 0
    while k < draws:
        W = wishart(df=nu, scale=Shat_inv).rvs(random_state=rng)
        Sig = np.linalg.inv(W)
        Ls = np.linalg.cholesky(Sig)
        B = Bhat + L_xx @ rng.standard_normal(Bhat.shape) @ Ls.T
        Pk = None
        for _ in range(MAX_TENTATIVAS):
            tent += 1
            Pk = casar_colunas(Ls @ rotacao(rng, N), S)
            if Pk is not None:
                break
        if Pk is None:
            continue
        Phi = [B[(l - 1) * N:l * N].T for l in range(1, p + 1)]
        E = Yt - X @ B
        U = E @ np.linalg.inv(Pk).T
        Th = irf(Phi, Pk, H)
        irf_list.append(Th[:, :, :4])
        for j in range(N):
            for v in range(N):
                f = np.convolve(U[:, j], Th[v, j])[:Tn]
                hd_soma[:, v, j] += f
                for nome, m in iv.items():
                    for var, iv_ in ib.items():
                        if v == iv_:
                            jd[nome][var][k, j] = f[m].sum()
        u_soma += U
        k += 1
    hd = hd_soma / draws
    return {"datas": datas, "Y": Yt, "hd": hd, "drift": Yt - hd.sum(2), "choques": u_soma / draws,
            "irf": np.median(np.stack(irf_list), axis=0), "aceitacao": draws / tent, "janelas": jd,
            "janelas_def": {k: (str(a), str(b)) for k, (a, b) in (janelas or {}).items()}}


def resumo_janela(r: dict, inicio, fim, var="brl"):
    """Contribuição acumulada de cada choque numa janela.

    Parameters
    ----------
    r : dict
        Saída de `estimar`.
    inicio, fim : str or pandas.Timestamp
        Início (exclusivo) e fim (inclusivo).
    var : str, default "brl"
        Variável.

    Returns
    -------
    dict
        ``{choque: contribuição}``, ``drift`` e ``total`` (variação
        acumulada observada), nas unidades da variável (% ou p.p.).
    """
    i = (r["datas"] > pd.Timestamp(inicio)) & (r["datas"] <= pd.Timestamp(fim))
    v = list(VARIAVEIS).index(var)
    out = {c: float(r["hd"][i, v, j].sum()) for j, c in enumerate(CHOQUES)}
    out["drift"] = float(r["drift"][i, v].sum())
    out["total"] = float(r["Y"][i, v].sum())
    return out

"""Leque de incerteza da projeção.

Incerteza que o próprio modelo atribui à projeção: a do estado no último
trimestre do histórico (covariância do filtro de Kalman) mais a dos choques
futuros, propagadas pela forma reduzida ``x(t) = c + P·x(t-1) + Q·e(t)``. As
larguras dependem só da vintage; a mesma largura vale em torno da base e da
projeção da casa, porque o modelo é linear e os tunes entram como choques
fixos ([ADR 0023](../../adr/0023-leque-de-incerteza.md)).

A mesma conta está em ``site/motor.js`` (``covariancias``, ``bandas`` e
``dpAnual``); o teste de paridade compara as duas.
"""
from __future__ import annotations

import numpy as np

from blocos.mercado import ALFA_CAMBIO, ALFA_SELIC

from . import modelo as M

NIVEIS = {50: 0.6744897501960817, 70: 1.0364333894937898, 90: 1.6448536269514722}
"""Níveis de probabilidade das faixas (%) e o quantil normal correspondente."""

VARS_ANUAIS = ["L_GDP", "D4L_CPI", "RS", "L_S", "L_GDP_GAP"]
"""Variáveis do modelo que entram nas contas anuais (`dp_anual`)."""


def condicionar(Pv: np.ndarray, i: int) -> np.ndarray:
    """Covariância do estado sabendo o valor exato da variável `i`.

    Usado para o câmbio nominal, que no último trimestre vem da PTAX e não do
    filtro: ``Pv − Pv[:, i]·Pv[i, :] / Pv[i, i]``.

    Parameters
    ----------
    Pv : numpy.ndarray
        Covariância n × n do estado, nas unidades do modelo.
    i : int
        Índice da variável observada sem erro.

    Returns
    -------
    numpy.ndarray
        Covariância condicionada, n × n.
    """
    if Pv[i, i] <= 0:
        return Pv.copy()
    out = Pv - np.outer(Pv[:, i], Pv[i, :]) / Pv[i, i]
    return (out + out.T) / 2


def covariancias(sol, P0: np.ndarray, h: int, desvios=None, inicio=None) -> np.ndarray:
    """Covariância do erro de projeção a cada horizonte.

    ``Σ(1) = P·P0·P' + QQ`` e ``Σ(k) = P·Σ(k−1)·P' + QQ``, com
    ``QQ = Q·diag(σ²)·Q'``. Com a borda irregular, os primeiros trimestres já
    têm dados parciais no filtro: ``Σ(k)`` é a covariância suavizada deles
    (`inicio`), e a recursão continua a partir da última.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    P0 : numpy.ndarray
        Covariância do estado no último trimestre do histórico (n × n), nas
        unidades do modelo.
    h : int
        Horizonte, em trimestres.
    desvios : dict, optional
        Desvios-padrão dos choques. Padrão: `modelo.CHOQUES`.
    inicio : sequence of numpy.ndarray, optional
        Covariâncias suavizadas dos k primeiros trimestres da projeção (borda
        irregular, `qpm.rodada.filtrar`), k × n × n. Substituem a recursão
        nesses trimestres.

    Returns
    -------
    numpy.ndarray
        Array h × n × n, trimestral, nas unidades do modelo ao quadrado.
    """
    m = sol.modelo
    sig = np.array([(desvios or M.CHOQUES)[s] for s in m.choques])
    QQ = sol.Q @ np.diag(sig**2) @ sol.Q.T
    S = np.asarray(P0, float)
    ini = [] if inicio is None else [np.asarray(c, float) for c in inicio]
    out = np.zeros((h, *S.shape))
    for k in range(h):
        S = ini[k] if k < len(ini) else sol.P @ S @ sol.P.T + QQ
        out[k] = S
    return out


def _indice(m, v):
    return m.idx("L_S" if v == "S" else v)


def bandas(sol, X: np.ndarray, Sig: np.ndarray, variaveis, niveis=(50, 70, 90)):
    """Faixas de probabilidade em torno de uma trajetória, na unidade exibida.

    A faixa é ``exibir(x ± z·dp)``: exata para cada trimestre, porque a
    conversão para a unidade exibida é monótona.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    X : numpy.ndarray
        Trajetória h × n (base ou casa), nas unidades do modelo.
    Sig : numpy.ndarray
        Saída de `covariancias`.
    variaveis : list of str
        Variáveis (``"S"`` é o câmbio nominal).
    niveis : sequence of int
        Níveis de probabilidade (chaves de `NIVEIS`).

    Returns
    -------
    dict
        ``{var: {"dp": [...], "50": {"inferior": [...], "superior": [...]}, ...}}``;
        ``dp`` nas unidades do modelo, faixas na unidade exibida.
    """
    from .motor import exibir
    m = sol.modelo
    out = {}
    for v in variaveis:
        i = _indice(m, v)
        dp = np.sqrt(np.maximum(Sig[:, i, i], 0))
        d = {"dp": [round(float(x), 6) for x in dp]}
        for n in niveis:
            z = NIVEIS[n]
            d[str(n)] = {"inferior": [round(float(x), 4) for x in exibir(v, X[:, i] - z * dp, m)],
                         "superior": [round(float(x), 4) for x in exibir(v, X[:, i] + z * dp, m)]}
        out[v] = d
    return out


def cov_cruzada(sol, Sig: np.ndarray, variaveis) -> np.ndarray:
    """Covariância entre horizontes das variáveis escolhidas.

    ``Cov(x(a), x(b)) = P^(a−b)·Σ(b)`` para ``a ≥ b``.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    Sig : numpy.ndarray
        Saída de `covariancias` (h × n × n).
    variaveis : list of str
        Variáveis do modelo (k).

    Returns
    -------
    numpy.ndarray
        Array k·h × k·h, ordenado por variável e depois por horizonte
        (``indice = j·h + passo − 1``), nas unidades do modelo ao quadrado.
    """
    m = sol.modelo
    h = Sig.shape[0]
    sel = [m.idx(v) for v in variaveis]
    k = len(sel)
    C = np.zeros((k * h, k * h))
    for b in range(h):
        Y = Sig[b]
        for a in range(b, h):
            bloco = Y[np.ix_(sel, sel)]
            for j1 in range(k):
                for j2 in range(k):
                    C[j1 * h + a, j2 * h + b] = bloco[j1, j2]
                    C[j2 * h + b, j1 * h + a] = bloco[j1, j2]
            Y = sol.P @ Y
    return C


def gradientes_anuais(trimestres, trimestres_proj, series):
    """Derivadas das contas anuais em relação às variáveis do modelo.

    As contas são as de `rodada.tabela_anual` e de `blocos.mercado.anual_mercado`.
    Cada derivada é tomada na trajetória dada (base ou casa) e vale para as
    variáveis de `VARS_ANUAIS` nos trimestres projetados.

    Parameters
    ----------
    trimestres : list of str
        Histórico e projeção (``"2026Q3"``).
    trimestres_proj : list of str
        Trimestres projetados.
    series : dict of list
        ``DLA_GDP``, ``D4L_CPI``, ``RS``, ``S`` e ``L_GDP_GAP`` na unidade
        exibida, alinhadas a `trimestres`.

    Returns
    -------
    dict
        ``{ano: {conta: {(variavel, passo): derivada}}}``, só para anos com
        algum trimestre projetado; derivadas da unidade exibida da conta em
        relação à unidade do modelo.
    """
    pos = {q: i for i, q in enumerate(trimestres)}
    passo = {q: i + 1 for i, q in enumerate(trimestres_proj)}
    taxa = lambda v, q: 1 + float(series[v][pos[q]]) / 100      # d exibido / d modelo, taxas em log
    cambio = lambda q: float(series["S"][pos[q]]) / 100
    nivel, nv = [], 1.0
    for g in series["DLA_GDP"]:
        nv *= 1.0 if g is None else (1 + float(g) / 100) ** 0.25
        nivel.append(nv)
    anos = sorted({int(q[:4]) for q in trimestres_proj})
    out = {}
    for a in anos:
        qs = [f"{a}Q{k}" for k in range(1, 5)]
        if not all(q in pos for q in qs):
            continue
        ant = [f"{a - 1}Q{k}" for k in range(1, 5)]
        g = {}
        def add(conta, v, q, d):
            if q in passo:
                g.setdefault(conta, {})
                g[conta][(v, passo[q])] = g[conta].get((v, passo[q]), 0.0) + d
        add("ipca", "D4L_CPI", qs[3], taxa("D4L_CPI", qs[3]))
        add("selic_4t", "RS", qs[3], taxa("RS", qs[3]))
        add("selic_fim", "RS", qs[3], (1 + ALFA_SELIC) * taxa("RS", qs[3]))
        add("selic_fim", "RS", qs[2], -ALFA_SELIC * taxa("RS", qs[2]))
        add("cambio_4t", "L_S", qs[3], cambio(qs[3]))
        add("cambio_dez", "L_S", qs[3], (1 + ALFA_CAMBIO) * cambio(qs[3]))
        add("cambio_dez", "L_S", qs[2], -ALFA_CAMBIO * cambio(qs[2]))
        for q in qs:
            add("selic_media", "RS", q, taxa("RS", q) / 4)
            add("cambio_media", "L_S", q, cambio(q) / 4)
            add("hiato_medio", "L_GDP_GAP", q, 0.25)
        if all(q in pos for q in ant):
            A = sum(nivel[pos[q]] for q in qs)
            B = sum(nivel[pos[q]] for q in ant)
            for q in qs:
                add("pib", "L_GDP", q, nivel[pos[q]] / B)
            for q in ant:
                add("pib", "L_GDP", q, -A * nivel[pos[q]] / B**2)
        out[a] = g
    return out


def dp_anual(C: np.ndarray, h: int, gradientes, variaveis=VARS_ANUAIS):
    """Desvio-padrão das contas anuais (método delta).

    Parameters
    ----------
    C : numpy.ndarray
        Saída de `cov_cruzada` para `variaveis`.
    h : int
        Horizonte da projeção, em trimestres.
    gradientes : dict
        Saída de `gradientes_anuais`.
    variaveis : list of str
        Ordem das variáveis em `C`.

    Returns
    -------
    list of dict
        Uma linha por ano: ``{"ano": 2027, "ipca": dp, "selic_fim": dp, ...}``,
        na unidade exibida de cada conta (p.p. ou R$/US$).
    """
    linhas = []
    for a, contas in gradientes.items():
        lin = {"ano": int(a)}
        for conta, g in contas.items():
            ix = [variaveis.index(v) * h + p - 1 for (v, p) in g]
            w = np.array(list(g.values()))
            var = float(w @ C[np.ix_(ix, ix)] @ w)
            lin[conta] = round(float(np.sqrt(max(var, 0.0))), 4)
        linhas.append(lin)
    return linhas


def leque(sol, P0, X, trimestres_hist, trimestres_proj, series, variaveis, desvios=None, inicio=None):
    """Bandas trimestrais e desvios anuais de uma trajetória.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    P0 : numpy.ndarray
        Covariância do estado no último trimestre do histórico.
    X : numpy.ndarray
        Trajetória projetada (h × n), nas unidades do modelo.
    trimestres_hist, trimestres_proj : list of str
        Trimestres do histórico e da projeção.
    series : dict of list
        Séries exibidas de histórico + projeção (ver `gradientes_anuais`).
    variaveis : list of str
        Variáveis com banda trimestral.
    desvios : dict, optional
        Desvios dos choques; padrão `modelo.CHOQUES`.
    inicio : sequence of numpy.ndarray, optional
        Covariâncias da borda irregular (ver `covariancias`).

    Returns
    -------
    dict
        ``{"bandas": ..., "anual_dp": [...]}`` (ver `bandas` e `dp_anual`).
    """
    h = len(trimestres_proj)
    Sig = covariancias(sol, P0, h, desvios, inicio)
    C = cov_cruzada(sol, Sig, VARS_ANUAIS)
    grad = gradientes_anuais(trimestres_hist + trimestres_proj, trimestres_proj, series)
    return {"bandas": bandas(sol, X, Sig, variaveis), "anual_dp": dp_anual(C, h, grad)}

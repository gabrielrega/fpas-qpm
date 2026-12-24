"""Decomposição por choques.

Como o modelo é linear, cada trajetória (histórico filtrado e projeção) é a
soma exata de uma parte que vem das condições iniciais e da constante (a
trajetória sem choques a partir do primeiro trimestre da amostra) com a
contribuição de cada choque:

``z_j(t) = P·z_j(t−1) + Q[:, j]·e_j(t)``, ``x(t) = x⁰(t) + Σ_j z_j(t)``.

No histórico, os choques são os suavizados pelo filtro; na projeção, são os
choques dos tunes, que explicam toda a diferença entre a casa e a base. As
contribuições ficam nas unidades do modelo (taxas em % a.a. contínua, próximas
de p.p.). Ver [ADR 0024](../../adr/0024-decomposicao-por-choques.md).

A propagação para a projeção também está em ``site/motor.js``
(``decompor``); o teste de paridade compara as duas.
"""
from __future__ import annotations

import numpy as np

from . import modelo as M


def choques_suavizados(sol, xs: np.ndarray) -> np.ndarray:
    """Choques implícitos no estado suavizado.

    Resolve ``Q·e(t) = x(t) − c − P·x(t−1)`` por mínimos quadrados para
    ``t ≥ 1`` (o primeiro trimestre fica como condição inicial), sem a linha do
    câmbio nominal ``L_S``: é uma identidade sem choque próprio, observada só a
    partir do último trimestre com câmbio real (PTAX).

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    xs : numpy.ndarray
        Estado suavizado, T × n, trimestral, nas unidades do modelo.

    Returns
    -------
    numpy.ndarray
        Choques T × m (linha 0 em zero), nas unidades de cada choque.
    """
    T = xs.shape[0]
    ok = np.ones(xs.shape[1], bool)
    ok[sol.modelo.idx("L_S")] = False
    E = np.zeros((T, sol.Q.shape[1]))
    R = xs[1:] - sol.c - xs[:-1] @ sol.P.T
    E[1:] = np.linalg.lstsq(sol.Q[ok], R[:, ok].T, rcond=None)[0].T
    return E


def grupos_indices(m):
    """Índices dos choques de cada grupo de `modelo.GRUPOS_CHOQUES`.

    Só os choques que existem no modelo de `m`; grupos sem nenhum ficam de
    fora. Assim a decomposição de uma vintage antiga (sem o bloco fiscal, por
    exemplo) usa os grupos que ela tinha, como ``site/motor.js``, que lê os
    grupos da própria vintage.

    Parameters
    ----------
    m : motor.Modelo
        Forma estrutural.

    Returns
    -------
    dict of list of int
    """
    out = {g: [m.choques.index(c) for c in cs if c in m.choques] for g, cs in M.GRUPOS_CHOQUES.items()}
    return {g: ix for g, ix in out.items() if ix}


def contribuicoes(sol, x_ini: np.ndarray, E: np.ndarray, z_ini=None):
    """Propaga condições iniciais e choques, separados por grupo.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    x_ini : numpy.ndarray
        Parte das condições iniciais no período anterior ao primeiro de `E`
        (n). No histórico, é o primeiro trimestre da amostra.
    E : numpy.ndarray
        Choques T × m.
    z_ini : dict of numpy.ndarray, optional
        Contribuição de cada grupo no período anterior (n), para continuar uma
        decomposição. Padrão: zero.

    Returns
    -------
    x0 : numpy.ndarray
        Parte das condições iniciais e da constante, T × n.
    z : dict of numpy.ndarray
        Contribuição de cada grupo, T × n.
    """
    m = sol.modelo
    gi = grupos_indices(m)
    T, n = E.shape[0], len(m.variaveis)
    x0 = np.zeros((T, n))
    z = {g: np.zeros((T, n)) for g in gi}
    xa = np.asarray(x_ini, float)
    za = {g: (np.zeros(n) if z_ini is None else np.asarray(z_ini[g], float)) for g in gi}
    for t in range(T):
        xa = sol.c + sol.P @ xa
        x0[t] = xa
        for g, ix in gi.items():
            za[g] = sol.P @ za[g] + sol.Q[:, ix] @ E[t, ix]
            z[g][t] = za[g]
    return x0, z


def historico(sol, xs: np.ndarray):
    """Decomposição do histórico filtrado.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    xs : numpy.ndarray
        Estado suavizado, T × n.

    Returns
    -------
    x0 : numpy.ndarray
        Condições iniciais e constante, T × n (linha 0 igual a ``xs[0]``).
    z : dict of numpy.ndarray
        Contribuições por grupo, T × n.
    residuo : float
        Maior diferença absoluta entre ``xs`` e a soma das partes, fora o
        câmbio nominal.
    """
    E = choques_suavizados(sol, xs)
    x0r, zr = contribuicoes(sol, xs[0], E[1:])
    n = xs.shape[1]
    x0 = np.vstack([xs[0], x0r])
    z = {g: np.vstack([np.zeros(n), v]) for g, v in zr.items()}
    soma = x0 + sum(z.values())
    dif = np.abs(soma - xs)
    dif[:, sol.modelo.idx("L_S")] = 0
    return x0, z, float(np.max(dif))


def para_estado(sol, xs: np.ndarray, desde: str, trimestres, variaveis=M.DECOMPOR):
    """Bloco ``decomposicao`` do ``estado.json`` da vintage.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    xs : numpy.ndarray
        Estado suavizado, T × n.
    desde : str
        Primeiro trimestre a gravar (``"2015Q1"``).
    trimestres : list of str
        Trimestres do histórico.
    variaveis : list of str
        Variáveis decompostas.

    Returns
    -------
    dict
        ``grupos`` (nomes), ``trimestres``, ``variaveis``, ``inicial`` e
        ``contrib`` (por variável, nas unidades do modelo) e, para continuar a
        conta na projeção, ``x0_final`` e ``z_final`` (vetores n no último
        trimestre).
    """
    m = sol.modelo
    x0, z, _ = historico(sol, xs)
    i0 = trimestres.index(desde) if desde in trimestres else 0
    r = lambda a: [round(float(v), 4) for v in a]
    return {
        "grupos": list(M.GRUPOS_CHOQUES),
        "trimestres": trimestres[i0:],
        "variaveis": list(variaveis),
        "inicial": {v: r(x0[i0:, m.idx(v)]) for v in variaveis},
        "contrib": {v: {g: r(z[g][i0:, m.idx(v)]) for g in z} for v in variaveis},
        "x0_final": [round(float(v), 8) for v in x0[-1]],
        "z_final": {g: [round(float(v), 8) for v in z[g][-1]] for g in z},
    }


def projecao(sol, dec: dict, E: np.ndarray, variaveis=None, EA=None, borda=None):
    """Continua a decomposição na projeção.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida.
    dec : dict
        Bloco ``decomposicao`` da vintage (`para_estado`).
    E : numpy.ndarray
        Choques da projeção (h × m): zero na base, os dos tunes na casa.
    variaveis : list of str, optional
        Padrão: as de `dec`.
    EA : numpy.ndarray, optional
        Choques antecipados dos tunes (h × m), somados ao grupo de cada um
        pela resposta antecipada (`motor.resposta`).
    borda : numpy.ndarray, optional
        Choques da borda irregular (k × m, `motor.projetar`). Entram nas
        contribuições dos grupos, como os choques do histórico, e não na parte
        dos tunes.

    Returns
    -------
    dict
        ``{"inicial": {var: [...]}, "contrib": {var: {grupo: [...]}},
        "tunes": {var: {grupo: [...]}}}``: condições iniciais, contribuição
        total de cada grupo (histórico + tunes) e só a dos tunes (o desvio da
        casa em relação à base), nas unidades do modelo.
    """
    m = sol.modelo
    variaveis = variaveis or dec["variaveis"]
    Eb = np.array(E, float)
    if borda is not None and len(borda):
        B = np.atleast_2d(np.asarray(borda, float))
        Eb[:B.shape[0]] += B
    x0, z = contribuicoes(sol, dec["x0_final"], Eb, dec["z_final"])
    _, zt = contribuicoes(sol, np.zeros(len(m.variaveis)), E)
    # a parte "inicial" de zt é c acumulado; só interessa a dos choques
    if EA is not None and np.any(EA):
        from .motor import resposta
        h = EA.shape[0]
        for g, ix in grupos_indices(m).items():
            for p, j in zip(*np.nonzero(EA[:, ix])):
                r_ = EA[p, ix[j]] * resposta(sol, ix[j], p + 1, h, antecipado=True)
                z[g] = z[g] + r_
                zt[g] = zt[g] + r_
    r = lambda a: [round(float(v), 4) for v in a]
    return {
        "inicial": {v: r(x0[:, m.idx(v)]) for v in variaveis},
        "contrib": {v: {g: r(z[g][:, m.idx(v)]) for g in z} for v in variaveis},
        "tunes": {v: {g: r(zt[g][:, m.idx(v)]) for g in zt} for v in variaveis},
    }


def chave_origem(tune) -> str:
    """Quem pediu o tune.

    Parameters
    ----------
    tune : dict
        Tune, com ``origem`` se veio de um satélite.

    Returns
    -------
    str
        Satélite, com o modo condicionado e a opção se houver
        (``"cambio|BEER"``), ou ``"julgamento"``.
    """
    o = tune.get("origem") or {}
    if not o.get("satelite"):
        return "julgamento"
    return "|".join(x for x in (o["satelite"], "condicionado" if o.get("modo") == "condicionado" else None, o.get("opcao")) if x)


def por_origem(sol, tunes, trimestres, E, EA, variaveis=("D4L_CPI", "RS", "L_GDP_GAP")) -> dict:
    """Efeito dos tunes de cada origem sobre a base.

    Os choques dos tunes são resolvidos juntos; cada um pertence a um tune, e as
    parcelas somam a diferença entre a casa e a base.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida da vintage (`congelar.solucao_da_vintage`).
    tunes : list of dict
        Tunes com ``var``, ``trimestre`` e, se houver, ``origem`` e ``antecipado``.
    trimestres : list of str
        Trimestres da projeção.
    E, EA : numpy.ndarray
        Choques-surpresa e antecipados dos tunes (h × m, `motor.projetar`).
    variaveis : sequence of str
        Variáveis decompostas.

    Returns
    -------
    dict
        Origem (`chave_origem`) → variável → lista por trimestre, nas unidades
        do modelo.
    """
    from .motor import resposta
    m, h, out = sol.modelo, len(trimestres), {}
    for t in tunes:
        p, j, ant = trimestres.index(t["trimestre"]), m.choques.index(m.tunaveis[t["var"]]["choque"]), bool(t.get("antecipado"))
        x = (EA if ant else E)[p, j] * resposta(sol, j, p + 1, h, antecipado=ant)
        o = out.setdefault(chave_origem(t), {v: np.zeros(h) for v in variaveis})
        for v in variaveis:
            o[v] += x[:, m.idx(v)]
    return {k: {v: [round(float(a), 4) for a in l] for v, l in o.items()} for k, o in out.items()}

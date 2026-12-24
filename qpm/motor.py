"""Motor do QPM: leitura das equações, solução de expectativas racionais,
filtro e suavizador de Kalman e projeção com tunes.

A solução tem a forma x_t = c + P x_{t-1} + Q e_t. É tudo que a interface
precisa para refazer a projeção no navegador (site/motor.js faz a mesma conta).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import sympy as sp

from . import modelo as M

_REF = re.compile(r"\b([A-Z][A-Z0-9_]*)\{([+-]\d+)\}")


# ---------------------------------------------------------------------------
# Leitura das equações
# ---------------------------------------------------------------------------
def _expandir(equacoes, choques):
    """Troca defasagens e avanços maiores que 1 por variáveis auxiliares.

    Devolve as equações com referências só a {-1}, {0} e {+1}, mais as
    equações auxiliares criadas.
    """
    novas, aux = [], {}

    def nome(var, k):
        if k == 0:
            return var
        if abs(k) == 1:
            return f"{var}{{{k:+d}}}"
        tipo = "LAG" if k < 0 else "LEAD"
        base = var
        for j in range(1, abs(k)):
            a = f"AUX_{var}_{tipo}{j}"
            if a not in aux:
                if k < 0:
                    aux[a] = f"{a} = {base}{{-1}}"
                else:
                    aux[a] = f"{a} = {base}{{+1}}"
            base = a
        return f"{base}{{{(-1 if k < 0 else 1):+d}}}"

    for eq in equacoes:
        novas.append(_REF.sub(lambda m: nome(m.group(1), int(m.group(2))), eq))
    return novas + list(aux.values())


@dataclass
class Modelo:
    """Forma estrutural linear do QPM.

    O sistema é ``A·E[x(t+1)] + B·x(t) + C·x(t-1) + D·e(t) + k = 0``, com uma
    equação por variável, todas trimestrais e nas unidades do modelo (níveis em
    100·log; taxas em % a.a. com capitalização contínua; ver `qpm.modelo`).

    Attributes
    ----------
    variaveis : list of str
        Variáveis endógenas, na ordem das equações (inclui as auxiliares
        ``AUX_*`` criadas para defasagens e avanços maiores que 1).
    choques : list of str
        Choques estruturais (``SHK_*``), na ordem de `modelo.CHOQUES`.
    A, B, C : numpy.ndarray
        Matrizes n × n dos coeficientes de x(t+1), x(t) e x(t-1).
    D : numpy.ndarray
        Matriz n × m dos coeficientes dos choques.
    k : numpy.ndarray
        Vetor n de constantes.
    params : dict
        Parâmetros usados na montagem (`modelo.PARAMETROS` com eventuais trocas).
    """
    variaveis: list[str]
    choques: list[str]
    A: np.ndarray  # coeficientes de x_{t+1}
    B: np.ndarray  # coeficientes de x_t
    C: np.ndarray  # coeficientes de x_{t-1}
    D: np.ndarray  # coeficientes dos choques
    k: np.ndarray  # constantes
    params: dict = field(default_factory=dict)

    def idx(self, v):
        """Posição de uma variável no vetor de estado.

        Parameters
        ----------
        v : str
            Nome da variável.

        Returns
        -------
        int
            Índice de `v` em `variaveis`.
        """
        return self.variaveis.index(v)


def ler_modelo(params=None) -> Modelo:
    """Monta a forma estrutural a partir das equações em texto de `qpm.modelo`.

    Cada equação é lida com sympy, os parâmetros são substituídos e os
    coeficientes de x(t+1), x(t), x(t-1) e dos choques vão para as matrizes
    A, B, C e D. Defasagens e avanços maiores que 1 viram variáveis auxiliares.

    Parameters
    ----------
    params : dict, optional
        Parâmetros que substituem os de `modelo.PARAMETROS` (útil nos testes de
        variantes). Os demais ficam como estão.

    Returns
    -------
    Modelo
        Matrizes do sistema, trimestrais, nas unidades do modelo.

    Raises
    ------
    ValueError
        Se uma variável for definida duas vezes, se aparecer símbolo
        desconhecido ou se uma equação não for linear.
    """
    params = dict(M.PARAMETROS, **(params or {}))
    choques = list(M.CHOQUES)
    eqs = _expandir(M.EQUACOES, choques)

    # Variáveis: lado esquerdo de cada equação, na ordem
    variaveis = [e.split("=")[0].strip() for e in eqs]
    if len(set(variaveis)) != len(variaveis):
        raise ValueError("variável definida duas vezes")
    n = len(variaveis)

    simb = {}

    def s(nome):
        if nome not in simb:
            simb[nome] = sp.Symbol(nome)
        return simb[nome]

    A = np.zeros((n, n)); B = np.zeros((n, n)); C = np.zeros((n, n))
    D = np.zeros((n, len(choques))); k = np.zeros(n)

    for i, eq in enumerate(eqs):
        esq, dir_ = eq.split("=", 1)
        texto = f"({esq}) - ({dir_})"
        texto = re.sub(r"\b([A-Z][A-Z0-9_]*)\{-1\}", r"\1__L", texto)
        texto = re.sub(r"\b([A-Z][A-Z0-9_]*)\{\+1\}", r"\1__F", texto)
        loc = {nm: s(nm) for nm in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", texto)
               if nm not in params}
        expr = sp.expand(sp.sympify(texto, locals=loc).subs(params))
        resto = expr
        for nm, sym in loc.items():
            c = float(expr.coeff(sym))
            resto = resto - c * sym
            if nm.endswith("__L"):
                C[i, variaveis.index(nm[:-3])] += c
            elif nm.endswith("__F"):
                A[i, variaveis.index(nm[:-3])] += c
            elif nm in choques:
                D[i, choques.index(nm)] += c
            elif nm in variaveis:
                B[i, variaveis.index(nm)] += c
            else:
                raise ValueError(f"símbolo desconhecido {nm} na equação: {eq}")
        resto = sp.simplify(resto)
        if resto.free_symbols:
            raise ValueError(f"equação não linear: {eq}")
        k[i] = float(resto)

    return Modelo(variaveis, choques, A, B, C, D, k, params)


# ---------------------------------------------------------------------------
# Solução de expectativas racionais
# ---------------------------------------------------------------------------
@dataclass
class Solucao:
    """Solução de expectativas racionais do QPM.

    Forma reduzida ``x(t) = c + P·x(t-1) + Q·e(t)``, trimestral, nas unidades do
    modelo. É o que a vintage grava e o que ``site/motor.js`` usa para refazer a
    projeção no navegador.

    Attributes
    ----------
    modelo : Modelo
        Forma estrutural de origem.
    c : numpy.ndarray
        Vetor n de constantes.
    P : numpy.ndarray
        Matriz n × n de transição.
    Q : numpy.ndarray
        Matriz n × m de impacto dos choques.
    J : numpy.ndarray, optional
        Matriz n × n ``−(A·P + B)⁻¹·A`` dos choques antecipados: um choque
        conhecido k trimestres antes move o estado em ``J^k·Q`` no trimestre
        em que é anunciado (ver `projetar`).
    """
    modelo: Modelo
    c: np.ndarray
    P: np.ndarray
    Q: np.ndarray
    J: np.ndarray | None = None


def resolver(m: Modelo, tol=1e-12, max_iter=200000) -> Solucao:
    """Resolve as expectativas racionais do modelo.

    Encontra P em ``A·P² + B·P + C = 0`` pela iteração ``P ← −(B + A·P)⁻¹·C``,
    que converge para a solução estável quando ela existe e é única. Raízes
    unitárias das tendências (PIB potencial, câmbio real de equilíbrio) contam
    como estáveis. Depois verifica a condição de Blanchard-Kahn e calcula
    ``Q = −(A·P + B)⁻¹·D``, ``c = −(A·P + A + B)⁻¹·k`` e, para os choques
    antecipados, ``J = −(A·P + B)⁻¹·A``.

    Parameters
    ----------
    m : Modelo
        Forma estrutural.
    tol : float, default 1e-12
        Critério de convergência (máxima diferença absoluta entre iterações).
    max_iter : int, default 200000
        Número máximo de iterações.

    Returns
    -------
    Solucao
        Forma reduzida trimestral, nas unidades do modelo.

    Raises
    ------
    RuntimeError
        Se a iteração não convergir, se o resíduo da equação matricial passar de
        1e-8, se a solução for explosiva ou se a condição de Blanchard-Kahn
        falhar.
    """
    n = len(m.variaveis)
    P = np.zeros((n, n))
    for it in range(max_iter):
        Pn = -np.linalg.solve(m.B + m.A @ P, m.C)
        if np.max(np.abs(Pn - P)) < tol:
            P = Pn
            break
        P = Pn
    else:
        raise RuntimeError("solução não convergiu")

    res = m.A @ P @ P + m.B @ P + m.C
    if np.max(np.abs(res)) > 1e-8:
        raise RuntimeError(f"resíduo alto na solução: {np.max(np.abs(res)):.2e}")
    raiz = np.max(np.abs(np.linalg.eigvals(P)))
    if raiz > 1 + 1e-6:
        raise RuntimeError(f"solução explosiva (raiz {raiz:.4f})")
    _checar_unicidade(m)

    F = m.A @ P + m.B
    Q = -np.linalg.solve(F, m.D)
    c = -np.linalg.solve(m.A @ P + m.A + m.B, m.k)
    J = -np.linalg.solve(F, m.A)
    return Solucao(m, c, P, Q, J)


def _checar_unicidade(m: Modelo):
    """Condição de Blanchard-Kahn pelo número de raízes estáveis do sistema."""
    from scipy.linalg import ordqz
    n = len(m.variaveis)
    I = np.eye(n); Z = np.zeros((n, n))
    S = np.block([[m.A, m.B], [Z, I]])
    T = np.block([[Z, -m.C], [I, Z]])
    _, _, alpha, beta, _, _ = ordqz(T, S, output="complex")
    with np.errstate(divide="ignore", invalid="ignore"):
        lam = np.abs(alpha) / np.abs(beta)
    estaveis = int(np.sum(lam <= 1 + 1e-6))
    if estaveis != n:
        raise RuntimeError(f"Blanchard-Kahn: {estaveis} raízes estáveis para {n} variáveis")


# ---------------------------------------------------------------------------
# Filtro e suavizador de Kalman
# ---------------------------------------------------------------------------
def kalman(sol: Solucao, Y: np.ndarray, observaveis: list[str],
           var_med=1e-4, var_inicial=1e4, desvios=None, cov_final=False, covs=False):
    """Filtro e suavizador de Kalman sobre a forma reduzida.

    Estado ``x(t) = c + P·x(t-1) + Q·e(t)``, com ``e ~ N(0, diag(σ²))``;
    medida ``y(t) = H·x(t) + u(t)``, em que H seleciona as observáveis e u tem
    variância `var_med`. Dados faltantes (NaN) são tratados trimestre a
    trimestre. O suavizador é o de Rauch-Tung-Striebel.

    Parameters
    ----------
    sol : Solucao
        Solução do modelo.
    Y : numpy.ndarray
        Matriz T × k das observáveis, trimestral, nas unidades do modelo
        (níveis em 100·log; taxas em % a.a. contínuas), com NaN onde falta dado.
    observaveis : list of str
        Nome das k colunas de `Y` (variáveis do modelo).
    var_med : float, default 1e-4
        Variância do erro de medida, igual para todas as observáveis.
    var_inicial : float, default 1e4
        Variância inicial do estado (inicialização quase difusa, com estado
        inicial zero).
    desvios : dict, optional
        Desvios-padrão dos choques por nome. Padrão: `modelo.CHOQUES`. Para
        refazer o filtro de uma vintage antiga, passe os dela.
    cov_final : bool, default False
        Se verdadeiro, devolve também a covariância do estado no último
        trimestre (filtrada, igual à suavizada nesse ponto), base do leque de
        incerteza (`qpm.leque`).
    covs : bool, default False
        Se verdadeiro, devolve também as covariâncias suavizadas do estado em
        todos os trimestres (Rauch-Tung-Striebel), usadas na borda irregular
        (`qpm.rodada.filtrar`). Tem precedência sobre `cov_final`.

    Returns
    -------
    numpy.ndarray
        Estado suavizado, T × n, trimestral, nas unidades do modelo.
    numpy.ndarray
        Só com ``cov_final=True``: covariância n × n do estado no último
        trimestre, nas unidades do modelo ao quadrado. Com ``covs=True``:
        covariâncias suavizadas, T × n × n.
    """
    m = sol.modelo
    n = len(m.variaveis)
    H = np.zeros((len(observaveis), n))
    for j, v in enumerate(observaveis):
        H[j, m.idx(v)] = 1.0
    sig = np.array([(desvios or M.CHOQUES)[s] for s in m.choques])
    QQ = sol.Q @ np.diag(sig**2) @ sol.Q.T
    T_ = Y.shape[0]

    x = np.zeros(n); Pv = np.eye(n) * var_inicial
    xp = np.zeros((T_, n)); Pp = np.zeros((T_, n, n))
    xf = np.zeros((T_, n)); Pf = np.zeros((T_, n, n))
    for t in range(T_):
        x = sol.c + sol.P @ x
        Pv = sol.P @ Pv @ sol.P.T + QQ
        xp[t], Pp[t] = x, Pv
        ok = ~np.isnan(Y[t])
        if ok.any():
            Ht = H[ok]
            v = Y[t, ok] - Ht @ x
            S = Ht @ Pv @ Ht.T + np.eye(ok.sum()) * var_med
            K = np.linalg.solve(S, Ht @ Pv).T
            x = x + K @ v
            IKH = np.eye(n) - K @ Ht
            Pv = IKH @ Pv @ IKH.T + K @ (np.eye(ok.sum()) * var_med) @ K.T
        Pv = (Pv + Pv.T) / 2
        xf[t], Pf[t] = x, Pv

    xs = xf.copy()
    Ps = Pf.copy() if covs else None
    for t in range(T_ - 2, -1, -1):
        J = Pf[t] @ sol.P.T @ np.linalg.pinv(Pp[t + 1], rcond=1e-10)
        xs[t] = xf[t] + J @ (xs[t + 1] - xp[t + 1])
        if covs:
            Ps[t] = Pf[t] + J @ (Ps[t + 1] - Pp[t + 1]) @ J.T
            Ps[t] = (Ps[t] + Ps[t].T) / 2
    if covs:
        return xs, Ps
    if cov_final:
        return xs, Pf[-1].copy()
    return xs


# ---------------------------------------------------------------------------
# Projeção com tunes
# ---------------------------------------------------------------------------
def _definicao(m, nome):
    # a solução de uma vintage traz as próprias definições (`congelar.solucao_da_vintage`)
    return getattr(m, nome, None) or getattr(M, nome.upper())


def alvo_linha(sol: Solucao, var: str):
    """Linha do vetor de estado e conversão de unidade para um tune.

    Parameters
    ----------
    sol : Solucao
        Solução do modelo.
    var : str
        Variável tunável (`modelo.TUNAVEIS`). ``"S"`` é o câmbio nominal R$/US$.

    Returns
    -------
    int
        Índice da variável no estado (``L_S`` para ``"S"``).
    callable
        Converte o valor do tune da unidade exibida para a do modelo: R$/US$ para
        100·log; % a.a. comum para 100·log(1 + v/100) nas taxas de
        `modelo.TAXAS_LOG`; identidade nas demais.
    """
    m = sol.modelo
    if var == "S":
        return m.idx("L_S"), lambda v: 100.0 * np.log(v)
    if var in _definicao(m, "niveis_log"):
        return m.idx(var), lambda v: 100.0 * np.log(v)
    if var in _definicao(m, "taxas_log"):
        return m.idx(var), lambda v: 100.0 * np.log1p(v / 100.0)
    return m.idx(var), lambda v: v


def exibir(var: str, valores, m=None):
    """Converte da unidade do modelo para a unidade mostrada ao analista.

    Parameters
    ----------
    var : str
        Nome da variável. ``"S"`` e ``"L_S"`` são o câmbio nominal.
    valores : array_like
        Valores na unidade do modelo.
    m : Modelo, optional
        Modelo de uma vintage, com as unidades dela. Padrão: `qpm.modelo`.

    Returns
    -------
    numpy.ndarray
        Câmbio em R$/US$ (``exp(x/100)``); taxas de `modelo.TAXAS_LOG` em % a.a.
        comum (``(exp(x/100) − 1)·100``); demais variáveis sem mudança (hiatos em
        %, prêmio em p.p.).
    """
    v = np.asarray(valores, float)
    if var == "S" or var in _definicao(m, "niveis_log"):
        return np.exp(v / 100.0)
    if var in _definicao(m, "taxas_log"):
        return np.expm1(v / 100.0) * 100.0
    return v


def resposta(sol: Solucao, coluna: int, passo: int, h: int, antecipado=False):
    """Efeito de um choque unitário na trajetória projetada.

    Parameters
    ----------
    sol : Solucao
        Solução do modelo (com ``J`` se `antecipado`).
    coluna : int
        Índice do choque.
    passo : int
        Trimestre do choque (1 a h).
    h : int
        Horizonte, em trimestres.
    antecipado : bool, default False
        Sem antecipação, o choque é surpresa: nada muda antes de `passo` e
        ``x(passo) = Q·e``. Antecipado, os agentes o conhecem desde o início
        da projeção: ``x(p) = P·x(p−1) + J^(passo−p)·Q·e`` para ``p ≤ passo``,
        e o efeito começa antes do trimestre do choque.

    Returns
    -------
    numpy.ndarray
        h × n, nas unidades do modelo por unidade do choque.
    """
    n = sol.P.shape[0]
    q = sol.Q[:, coluna]
    out = np.zeros((h, n))
    if antecipado:
        g = [q]
        for _ in range(passo - 1):
            g.append(sol.J @ g[-1])
    y = np.zeros(n)
    for p in range(1, h + 1):
        y = sol.P @ y
        if antecipado and p <= passo:
            y = y + g[passo - p]
        elif not antecipado and p == passo:
            y = y + q
        out[p - 1] = y
    return out


def projetar(sol: Solucao, x0: np.ndarray, h: int, tunes=None, separar=False, borda=None):
    """Projeta o modelo a partir de um estado, com tunes exatos.

    Sem tunes, a projeção é ``x(p) = c + P·x(p−1)``. Cada tune fixa uma
    variável num trimestre com o choque associado (`modelo.TUNAVEIS`), e todos
    os choques são resolvidos juntos, num sistema linear com um choque por
    tune: o modelo é linear, então a trajetória é a base mais a soma das
    respostas (`resposta`). Por padrão o choque é uma surpresa no trimestre
    do tune; com ``"antecipado": True``, os agentes o conhecem desde o início
    da projeção (trajetória de Selic anunciada, reajuste contratado), e as
    expectativas reagem antes.

    Parameters
    ----------
    sol : Solucao
        Solução do modelo.
    x0 : numpy.ndarray
        Estado no último trimestre do histórico (unidades do modelo).
    h : int
        Horizonte, em trimestres.
    tunes : list of dict, optional
        Cada tune tem ``"var"`` (variável tunável), ``"passo"`` (1 a h),
        ``"valor"`` (na unidade exibida: % a.a. comum, %, R$/US$) e,
        opcionalmente, ``"antecipado"`` (bool).
    separar : bool, default False
        Se verdadeiro, devolve também os choques antecipados à parte.
    borda : numpy.ndarray, optional
        Choques da borda irregular, k × m (k ≤ h), nas unidades dos choques:
        os que o filtro atribui aos primeiros k trimestres da projeção a partir
        dos dados já divulgados deles (Selic, câmbio e expectativas no
        trimestre em curso; toda série cujo trimestre já fechou). A base passa a
        ser ``x(p) = c + P·x(p−1) + Q·borda(p)`` nesses trimestres
        (`qpm.rodada.filtrar`, ADR 0043). Não entram em `E`: os tunes se
        somam por cima.

    Returns
    -------
    X : numpy.ndarray
        Trajetória h × n, trimestral, nas unidades do modelo.
    E : numpy.ndarray
        Choques-surpresa usados, h × m, nas unidades dos choques (divida pelo
        desvio para ter em desvios-padrão). Sem `separar`, inclui também os
        antecipados, no trimestre de cada um.
    EA : numpy.ndarray
        Só com `separar`: choques antecipados, h × m.

    Raises
    ------
    ValueError
        Se dois tunes do mesmo trimestre usarem o mesmo choque, ou se houver
        tune antecipado numa solução sem ``J``.
    numpy.linalg.LinAlgError
        Se o sistema dos tunes for singular.
    """
    m = sol.modelo
    n, ns = len(m.variaveis), len(m.choques)
    X = np.zeros((h, n))
    x = np.asarray(x0, float)
    B = np.zeros((0, ns)) if borda is None else np.atleast_2d(np.asarray(borda, float))
    for p in range(h):
        x = sol.c + sol.P @ x
        if p < B.shape[0]:
            x = x + sol.Q @ B[p]
        X[p] = x
    E = np.zeros((h, ns)); EA = np.zeros((h, ns))
    tunes = list(tunes or [])
    if tunes:
        vistos, linhas, alvos, resp, meta = set(), [], [], [], []
        for t in tunes:
            passo = int(t["passo"])
            i, f = alvo_linha(sol, t["var"])
            ch = m.choques.index(_definicao(m, "tunaveis")[t["var"]]["choque"])
            if (passo, ch) in vistos:
                raise ValueError(f"dois tunes no passo {passo} usam o mesmo choque ({m.choques[ch]})")
            vistos.add((passo, ch))
            ant = bool(t.get("antecipado"))
            if ant and getattr(sol, "J", None) is None:
                raise ValueError("a vintage não tem a matriz J dos choques antecipados")
            linhas.append((passo - 1, i)); alvos.append(f(float(t["valor"])))
            resp.append(resposta(sol, ch, passo, h, ant)); meta.append((passo - 1, ch, ant))
        G = np.array([[r[p, i] for r in resp] for (p, i) in linhas])
        b = np.array([a - X[p, i] for a, (p, i) in zip(alvos, linhas)])
        e = np.linalg.solve(G, b)
        for ek, r, (p, ch, ant) in zip(e, resp, meta):
            X = X + ek * r
            (EA if ant else E)[p, ch] += ek
    if separar:
        return X, E, EA
    return X, E + EA

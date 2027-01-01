"""Estimação conjunta do núcleo: parâmetros estruturais e desvios dos choques (ADR 0046).

Máximo a posteriori (MAP) da verossimilhança do filtro de Kalman, com prioris
centradas na calibração de `qpm.modelo`:

- parâmetros entre 0 e 1 (persistências, pesos): beta com média na calibração
  e desvio `DP_BETA` (menor perto das bordas);
- parâmetros positivos (sensibilidades e respostas): gama com média na
  calibração e desvio relativo `DP_REL_GAMA`;
- estados estacionários (`NIVEIS`, só quando pedidos): normal;
- desvios dos choques: log-normal em torno da calibração antiga, como no
  ADR 0033 (`analises.estimar_variancias`).

O centro das prioris é a calibração anterior à 1.18.0 (`CENTROS`), e não o
valor em uso: os valores em uso já saíram desta amostra, e centrar neles
contaria os dados duas vezes.

Por padrão ficam fixos os estados estacionários (crescimento, prêmio, dívida,
primário, EUA), os pesos do IPCA, a regra fiscal, a persistência da meta
percebida, o peso da meta do CMN na meta do BC (ADR 0045) e o câmbio fora da IS
(``b4``). `analises.teste_nucleo_7c` libera o r − g (ADR 0065).

Para a otimização ser viável, as matrizes do modelo são montadas uma vez com os
parâmetros livres em símbolo (`Construtor`); cada avaliação só calcula os
coeficientes e resolve o modelo.

Uso: ``python -m analises.estimacao_conjunta [--ate 2022Q4] [--saida arquivo.json]``
"""
from __future__ import annotations

import argparse
import json
import re
import time

import numpy as np
import pandas as pd
import sympy as sp
from scipy import optimize, stats

from qpm import modelo as M
from qpm import motor

from . import estimar_variancias as EV
from . import rapido
from . import teste_curva_is as T

LIVRES = {
    # nome: tipo da priori ("beta" em (0, 1) ou "gama" positiva)
    "b1": "beta", "b2": "gama", "b3": "gama", "b5": "gama", "b6": "gama",
    "a1": "beta", "a2": "gama", "a3": "beta", "a4": "beta", "rho_n": "beta",
    "g1": "beta", "g2": "gama", "g3": "gama",
    "e1": "beta",
    "c_cred": "beta", "rho_e12": "beta",
    "rho_prem": "beta", "rho_spr": "beta", "c_spr": "gama", "rho_g": "beta",
    "tau1": "beta", "tau2": "gama", "kappa": "gama", "rho_k": "beta", "c_k": "gama", "rho_ftg": "beta",
}
"""Parâmetros estimados e a família da priori de cada um."""

NIVEIS = {"prem_ss": 1.0, "g_ss": 0.5, "aj_div": 1.0}
"""Estados estacionários que podem ser estimados e o desvio da priori normal: prêmio (p.p.), crescimento potencial (% a.a.) e ajuste médio da dívida (% do PIB por ano)."""
GAMA_EXTRA = ["f_div"]
"""Parâmetros positivos fora de `LIVRES` que podem ser estimados (priori gama): reação do primário à dívida."""

CENTROS = {
    "b1": 0.70, "b2": 0.15, "b3": 0.05, "b5": 0.10, "b6": 0.10, "a1": 0.75, "a2": 0.10, "a3": 0.75, "a4": 0.25,
    "rho_n": 0.60, "g1": 0.80, "g2": 1.50, "g3": 0.50, "e1": 0.40, "c_cred": 0.02, "rho_e12": 0.50,
    "rho_prem": 0.95, "rho_spr": 0.85, "c_spr": 0.30, "rho_g": 0.90,
    "tau1": 0.68, "tau2": 0.17, "kappa": 0.78, "rho_k": 0.95, "c_k": 0.05, "rho_ftg": 0.60,
    "prem_ss": 5.75, "g_ss": 2.00, "f_div": 0.03, "aj_div": 0.0,
}
"""Centro das prioris: a calibração anterior à estimação da 1.18.0 (coluna "Antes" do ADR 0046) e, na função de produção, a calibração de partida do ADR 0084."""

PANDEMIA = pd.period_range("2020Q1", "2021Q2", freq="Q")
"""Trimestres sem produto nem fatores na estimação (ADR 0084)."""
MASCARA = ["L_GDP", "L_GDP_RW_GAP", *M.FATORES]
"""Observáveis em branco na pandemia."""


def sem_pandemia(base):
    """Base sem o produto e os fatores de 2020T1 a 2021T2.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral do QPM (unidades do modelo). Não é alterada.

    Returns
    -------
    pandas.DataFrame
        Com `MASCARA` em branco em `PANDEMIA`.
    """
    b = base.copy()
    b.loc[b.index.isin(PANDEMIA), [c for c in MASCARA if c in b]] = np.nan
    return b

DERIVADOS = {"prim_ss": "div_ss/100*(rrrw_ss + dz_ss + prem_ss - g_ss)"}
"""Parâmetros calculados a partir de outros: mudam junto quando um dos componentes é estimado."""


def familia(nome):
    """Família da priori de um parâmetro: ``"beta"``, ``"gama"`` ou ``"normal"``.

    Parameters
    ----------
    nome : str
        Parâmetro de `LIVRES`, `NIVEIS` ou `GAMA_EXTRA`.

    Returns
    -------
    str
    """
    if nome in NIVEIS:
        return "normal"
    return "gama" if nome in GAMA_EXTRA else LIVRES[nome]


DP_BETA = 0.10
"""Desvio-padrão das prioris beta (persistências e pesos); perto de 0 ou 1, no máximo metade da distância à borda."""
DP_REL_GAMA = 0.50
"""Desvio-padrão relativo das prioris gama (desvio / média)."""


class Construtor:
    """Monta a forma estrutural rapidamente para valores dos parâmetros livres.

    Lê as equações de `qpm.modelo` uma vez, com os parâmetros de `livres` em
    símbolo e os demais substituídos, e compila cada coeficiente (polinômio nos
    livres) com `sympy.lambdify`. Equivale a `qpm.motor.ler_modelo` com os
    mesmos parâmetros (testado em `tests/test_estimacao.py`).

    Parameters
    ----------
    livres : list of str
        Parâmetros que variam.
    fixos : dict, optional
        Parâmetros fixos; padrão `modelo.PARAMETROS`.
    derivados : dict, optional
        Expressões dos parâmetros calculados; padrão `DERIVADOS`. Só valem
        quando algum componente está em `livres`.
    """

    def __init__(self, livres, fixos=None, derivados=None):
        self.livres = list(livres)
        nomes = lambda e: set(re.findall(r"[A-Za-z_]\w*", e))
        self.derivados = {k: e for k, e in (DERIVADOS if derivados is None else derivados).items()
                          if nomes(e) & set(self.livres)}
        fixos = {k: v for k, v in dict(M.PARAMETROS, **(fixos or {})).items() if k not in self.livres}
        self.fixos = fixos
        choques = list(M.CHOQUES)
        eqs = motor._expandir(M.EQUACOES, choques)
        variaveis = [e.split("=")[0].strip() for e in eqs]
        n = len(variaveis)
        psim = [sp.Symbol(p) for p in self.livres]
        troca = dict(fixos, **{k: sp.sympify(e, locals={p: sp.Symbol(p) for p in nomes(e)}).subs(fixos)
                               for k, e in self.derivados.items()})
        simb = {}

        def s(nome):
            if nome not in simb:
                simb[nome] = sp.Symbol(nome)
            return simb[nome]

        entradas = []   # (matriz, i, j, expr)
        for i, eq in enumerate(eqs):
            esq, dir_ = eq.split("=", 1)
            texto = f"({esq}) - ({dir_})"
            texto = re.sub(r"\b([A-Z][A-Z0-9_]*)\{-1\}", r"\1__L", texto)
            texto = re.sub(r"\b([A-Z][A-Z0-9_]*)\{\+1\}", r"\1__F", texto)
            loc = {nm: s(nm) for nm in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", texto)
                   if nm not in fixos and nm not in self.livres}
            loc.update({p: ps for p, ps in zip(self.livres, psim)})
            expr = sp.expand(sp.sympify(texto, locals=loc).subs(troca))
            vs = [nm for nm in loc if nm not in self.livres]
            resto = expr
            for nm in vs:
                c = expr.coeff(loc[nm])
                resto = resto - c * loc[nm]
                if nm.endswith("__L"):
                    entradas.append(("C", i, variaveis.index(nm[:-3]), c))
                elif nm.endswith("__F"):
                    entradas.append(("A", i, variaveis.index(nm[:-3]), c))
                elif nm in choques:
                    entradas.append(("D", i, choques.index(nm), c))
                elif nm in variaveis:
                    entradas.append(("B", i, variaveis.index(nm), c))
                else:
                    raise ValueError(f"símbolo desconhecido {nm} na equação: {eq}")
            entradas.append(("k", i, 0, sp.expand(resto)))
        self.variaveis, self.choques, self.n = variaveis, choques, n
        self._entradas = [(mt, i, j, sp.lambdify(psim, e, "numpy")) for mt, i, j, e in entradas]

    def modelo(self, valores) -> motor.Modelo:
        """Forma estrutural para um vetor de valores dos parâmetros livres.

        Parameters
        ----------
        valores : sequence of float
            Valores na ordem de `livres`.

        Returns
        -------
        qpm.motor.Modelo
            Matrizes trimestrais nas unidades do modelo.
        """
        n, m = self.n, len(self.choques)
        mats = {"A": np.zeros((n, n)), "B": np.zeros((n, n)), "C": np.zeros((n, n)),
                "D": np.zeros((n, m)), "k": np.zeros((n, 1))}
        for mt, i, j, f in self._entradas:
            mats[mt][i, j] += float(f(*valores))
        params = dict(self.fixos, **dict(zip(self.livres, map(float, valores))))
        for k, e in self.derivados.items():
            params[k] = float(sp.sympify(e, locals={p: params[p] for p in re.findall(r"[A-Za-z_]\w*", e)}))
        return motor.Modelo(self.variaveis, self.choques, mats["A"], mats["B"], mats["C"], mats["D"],
                            mats["k"][:, 0], params)


def priori_param(nome, x, centro):
    """Log-densidade da priori de um parâmetro estrutural.

    Parameters
    ----------
    nome : str
        Parâmetro (família em `LIVRES`).
    x : float
        Valor.
    centro : float
        Média da priori (a calibração).

    Returns
    -------
    float
        Log-densidade (``-inf`` fora do suporte).
    """
    if familia(nome) == "normal":
        return float(stats.norm.logpdf(x, centro, NIVEIS[nome]))
    if familia(nome) == "beta":
        mu = min(max(centro, 0.01), 0.99)
        sd = min(DP_BETA, 0.5 * min(mu, 1 - mu))   # perto das bordas, mais estreita (beta unimodal)
        k = mu * (1 - mu) / sd**2 - 1
        return float(stats.beta.logpdf(x, mu * k, (1 - mu) * k))
    if x <= 0:
        return -np.inf
    mu = max(centro, 1e-3)
    sd = DP_REL_GAMA * mu
    return float(stats.gamma.logpdf(x, (mu / sd) ** 2, scale=sd**2 / mu))


def _para_livre(nome, x):
    if familia(nome) == "normal":
        return x
    return np.log(x / (1 - x)) if familia(nome) == "beta" else np.log(x)


def _do_livre(nome, z):
    if familia(nome) == "normal":
        return z
    return 1 / (1 + np.exp(-z)) if familia(nome) == "beta" else np.exp(z)


def estimar(base, ate=None, livres=None, priori_dp=EV.PRIORI_DP, fixos_choques=EV.FIXOS, maxiter=400, derivados=None,
            incerteza=False):
    """Máximo a posteriori conjunto dos parâmetros estruturais e dos desvios.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral (unidades do modelo).
    ate : str or pandas.Period, optional
        Último trimestre da amostra de estimação (padrão: a base inteira).
    livres : list of str, optional
        Parâmetros estimados; padrão: `LIVRES`.
    priori_dp : float, default `estimar_variancias.PRIORI_DP`
        Desvio da priori log-normal dos desvios dos choques.
    fixos_choques : list of str
        Choques com desvio fixo.
    maxiter : int, default 400
        Iterações do L-BFGS-B.
    derivados : dict, optional
        Parâmetros calculados (`DERIVADOS`).
    incerteza : bool, default False
        Calcular o desvio a posteriori dos parâmetros (hessiana numérica no
        ótimo, aproximação normal; cerca de um minuto).

    Returns
    -------
    dict
        ``parametros`` (estimados), ``desvios`` (todos os choques),
        ``ll`` e ``ll_calibrado`` (log-verossimilhança), ``lp`` (log-posteriori
        no ótimo), ``convergiu``, ``iteracoes``, ``segundos``, ``amostra`` e, com
        `incerteza`, ``dp`` (desvio a posteriori de cada parâmetro).
    """
    livres = list(livres or LIVRES)
    b = base.loc[:pd.Period(ate, freq="Q")] if ate is not None else base
    Y = b.reindex(columns=M.OBSERVAVEIS).to_numpy(float)
    cons = Construtor(livres, derivados=derivados)
    centro_p = {p: CENTROS[p] for p in livres}
    choques_livres = [s for s in M.CHOQUES if s not in fixos_choques]
    cal_s = np.log([EV.CALIBRACAO[s] for s in choques_livres])

    def desembrulha(th):
        vp = [_do_livre(p, z) for p, z in zip(livres, th[:len(livres)])]
        ds = dict(M.CHOQUES, **dict(zip(choques_livres, np.exp(th[len(livres):]))))
        return vp, ds

    memo = {}   # a derivada nos desvios não muda a solução do modelo

    def ll_de(vp, ds):
        ch = tuple(vp)
        if ch not in memo:
            memo.clear()
            memo[ch] = rapido.resolver(cons.modelo(vp))
        return rapido.verossimilhanca(memo[ch], Y, M.OBSERVAVEIS, ds)

    def neg_post(th):
        vp, ds = desembrulha(th)
        lp = sum(priori_param(p, x, centro_p[p]) for p, x in zip(livres, vp))
        lp += -0.5 * np.sum(((th[len(livres):] - cal_s) / priori_dp) ** 2)
        if not np.isfinite(lp):
            return 1e10
        # jacobiano da troca de variável (densidade em z, não em x)
        lp += sum({"beta": lambda x: np.log(x * (1 - x)), "gama": np.log, "normal": lambda x: 0.0}[familia(p)](x)
                  for p, x in zip(livres, vp))
        try:
            ll = ll_de(vp, ds)
        except (RuntimeError, np.linalg.LinAlgError, ValueError):
            return 1e10
        return -(ll + lp) if np.isfinite(ll) else 1e10

    th0 = np.r_[[_para_livre(p, M.PARAMETROS[p]) for p in livres],
                np.log([M.CHOQUES[s] for s in choques_livres])]
    ll_cal = ll_de([M.PARAMETROS[p] for p in livres], dict(M.CHOQUES))
    t0 = time.time()
    r = optimize.minimize(neg_post, th0, method="L-BFGS-B", options={"maxiter": maxiter})
    vp, ds = desembrulha(r.x)
    extra = {}
    if incerteza:
        n, h, f0 = len(r.x), 1e-2, neg_post(r.x)
        E = np.eye(n) * h
        f1 = np.array([[neg_post(r.x + s * E[i]) for i in range(n)] for s in (1, -1)])
        He = np.diag((f1[0] + f1[1] - 2 * f0) / h**2)
        for i in range(n):
            for j in range(i):
                He[i, j] = He[j, i] = (neg_post(r.x + E[i] + E[j]) - f1[0, i] - f1[0, j] + f0
                                       + neg_post(r.x - E[i] - E[j]) - f1[1, i] - f1[1, j] + f0) / (2 * h**2)
        dz = np.sqrt(np.diag(np.linalg.inv(He)))[:len(livres)]
        esc = {"beta": lambda x: x * (1 - x), "gama": lambda x: x, "normal": lambda x: 1.0}
        extra["dp"] = {p: float(d * esc[familia(p)](x)) for p, d, x in zip(livres, dz, vp)}
    return {**extra, "parametros": dict({p: float(x) for p, x in zip(livres, vp)},
                               **{k: cons.modelo(vp).params[k] for k in cons.derivados}),
            "desvios": {k: float(v) for k, v in ds.items()},
            "ll": ll_de(vp, ds), "ll_calibrado": ll_cal, "lp": -float(r.fun),
            "convergiu": bool(r.success), "iteracoes": int(r.nit), "segundos": round(time.time() - t0),
            "amostra": [str(b.index[0]), str(b.index[-1])]}


def main(argv=None):
    """Linha de comando: ``python -m analises.estimacao_conjunta``.

    Parameters
    ----------
    argv : list of str, optional
        ``--ate`` (fim da amostra, padrão 2022Q4; ``tudo`` para a base inteira), ``--com-pandemia``, ``--saida`` (JSON) e
        ``--fixar`` (parâmetros de `LIVRES` mantidos na calibração).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--ate", default="2022Q4")
    ap.add_argument("--saida")
    ap.add_argument("--fixar", nargs="*", default=[],
                    help="parâmetros de LIVRES que ficam na calibração")
    ap.add_argument("--com-pandemia", action="store_true", help="mantém 2020T1–2021T2 na amostra")
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    base = base if a.com_pandemia else sem_pandemia(base)
    r = estimar(base, None if a.ate == "tudo" else a.ate, livres=[p for p in LIVRES if p not in a.fixar])
    print(f"Base {v}; amostra {r['amostra'][0]}–{r['amostra'][1]}; {r['iteracoes']} iterações, "
          f"{r['segundos']} s, convergiu: {r['convergiu']}")
    print(f"Log-verossimilhança: calibrado {r['ll_calibrado']:.1f}, estimado {r['ll']:.1f}\n")
    tab = pd.DataFrame({"calibrado": {p: M.PARAMETROS[p] for p in r["parametros"]},
                        "estimado": r["parametros"]})
    print(tab.round(3).to_string())
    d = pd.DataFrame({"em uso": M.CHOQUES, "estimado": r["desvios"]})
    print("\nDesvios dos choques"); print(d.round(3).to_string())
    if a.saida:
        with open(a.saida, "w") as f:
            json.dump(r, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

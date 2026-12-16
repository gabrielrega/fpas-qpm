"""Estimação conjunta do núcleo: parâmetros estruturais e desvios dos choques (ADR 0046).

Máximo a posteriori (MAP) da verossimilhança do filtro de Kalman, com prioris
centradas na calibração de `qpm.modelo`:

- parâmetros entre 0 e 1 (persistências, pesos): beta com média na calibração
  e desvio `DP_BETA` (menor perto das bordas);
- parâmetros positivos (sensibilidades e respostas): gama com média na
  calibração e desvio relativo `DP_REL_GAMA`;
- desvios dos choques: log-normal em torno da calibração antiga, como no
  ADR 0033 (`analises.estimar_variancias`).

Ficam fixos os estados estacionários (crescimento, prêmio, dívida, primário,
EUA), os pesos do IPCA, a regra fiscal, a persistência da meta percebida, o
peso da meta do CMN na meta do BC (ADR 0045) e o câmbio fora da IS (``b4``).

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
from . import teste_curva_is as T

LIVRES = {
    # nome: tipo da priori ("beta" em (0, 1) ou "gama" positiva)
    "b1": "beta", "b2": "gama", "b3": "gama", "b5": "gama", "b6": "gama",
    "a1": "beta", "a2": "gama", "a3": "beta", "a4": "beta", "rho_n": "beta",
    "g1": "beta", "g2": "gama", "g3": "gama",
    "e1": "beta",
    "c_cred": "beta", "rho_e12": "beta",
    "rho_prem": "beta", "rho_spr": "beta", "c_spr": "gama", "rho_g": "beta",
}
"""Parâmetros estimados e a família da priori de cada um."""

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
    """

    def __init__(self, livres, fixos=None):
        self.livres = list(livres)
        fixos = {k: v for k, v in dict(M.PARAMETROS, **(fixos or {})).items() if k not in self.livres}
        self.fixos = fixos
        choques = list(M.CHOQUES)
        eqs = motor._expandir(M.EQUACOES, choques)
        variaveis = [e.split("=")[0].strip() for e in eqs]
        n = len(variaveis)
        psim = [sp.Symbol(p) for p in self.livres]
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
            expr = sp.expand(sp.sympify(texto, locals=loc).subs(fixos))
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
    if LIVRES[nome] == "beta":
        mu = min(max(centro, 0.01), 0.99)
        sd = min(DP_BETA, 0.5 * min(mu, 1 - mu))   # perto das bordas, mais estreita (beta unimodal)
        k = mu * (1 - mu) / sd**2 - 1
        return float(stats.beta.logpdf(x, mu * k, (1 - mu) * k))
    mu = max(centro, 1e-3)
    sd = DP_REL_GAMA * mu
    return float(stats.gamma.logpdf(x, (mu / sd) ** 2, scale=sd**2 / mu))


def _para_livre(nome, x):
    return np.log(x / (1 - x)) if LIVRES[nome] == "beta" else np.log(x)


def _do_livre(nome, z):
    return 1 / (1 + np.exp(-z)) if LIVRES[nome] == "beta" else np.exp(z)


def estimar(base, ate=None, livres=None, priori_dp=EV.PRIORI_DP, fixos_choques=EV.FIXOS, maxiter=400):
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

    Returns
    -------
    dict
        ``parametros`` (estimados), ``desvios`` (todos os choques),
        ``ll`` e ``ll_calibrado`` (log-verossimilhança), ``lp`` (log-posteriori
        no ótimo), ``convergiu``, ``iteracoes``, ``segundos`` e ``amostra``.
    """
    livres = list(livres or LIVRES)
    b = base.loc[:pd.Period(ate, freq="Q")] if ate is not None else base
    Y = b.reindex(columns=M.OBSERVAVEIS).to_numpy(float)
    cons = Construtor(livres)
    centro_p = {p: M.PARAMETROS[p] for p in livres}
    choques_livres = [s for s in M.CHOQUES if s not in fixos_choques]
    cal_s = np.log([EV.CALIBRACAO[s] for s in choques_livres])

    def desembrulha(th):
        vp = [_do_livre(p, z) for p, z in zip(livres, th[:len(livres)])]
        ds = dict(M.CHOQUES, **dict(zip(choques_livres, np.exp(th[len(livres):]))))
        return vp, ds

    def ll_de(vp, ds):
        sol = motor.resolver(cons.modelo(vp))
        return EV.verossimilhanca(sol, Y, M.OBSERVAVEIS, ds)

    def neg_post(th):
        vp, ds = desembrulha(th)
        lp = sum(priori_param(p, x, centro_p[p]) for p, x in zip(livres, vp))
        lp += -0.5 * np.sum(((th[len(livres):] - cal_s) / priori_dp) ** 2)
        if not np.isfinite(lp):
            return 1e10
        # jacobiano da troca de variável (densidade em z, não em x)
        lp += sum(np.log(x * (1 - x)) if LIVRES[p] == "beta" else np.log(x) for p, x in zip(livres, vp))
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
    return {"parametros": {p: float(x) for p, x in zip(livres, vp)},
            "desvios": {k: float(v) for k, v in ds.items()},
            "ll": ll_de(vp, ds), "ll_calibrado": ll_cal, "lp": -float(r.fun),
            "convergiu": bool(r.success), "iteracoes": int(r.nit), "segundos": round(time.time() - t0),
            "amostra": [str(b.index[0]), str(b.index[-1])]}


def main(argv=None):
    """Linha de comando: ``python -m analises.estimacao_conjunta``.

    Parameters
    ----------
    argv : list of str, optional
        ``--ate`` (fim da amostra, padrão 2022Q4), ``--saida`` (JSON) e
        ``--fixar`` (parâmetros de `LIVRES` mantidos na calibração).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--ate", default="2022Q4")
    ap.add_argument("--saida")
    ap.add_argument("--fixar", nargs="*", default=[],
                    help="parâmetros de LIVRES que ficam na calibração")
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    r = estimar(base, a.ate, livres=[p for p in LIVRES if p not in a.fixar])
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

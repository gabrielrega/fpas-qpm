"""Testes da estimação dos desvios dos choques (base sintética do modelo)."""
import numpy as np

from analises import estimar_variancias as EV
from qpm import modelo as M
from qpm import motor


def _simular(desvios, T=90, semente=0):
    sol = motor.resolver(motor.ler_modelo())
    m = sol.modelo
    rng = np.random.default_rng(semente)
    sig = np.array([desvios[s] for s in m.choques])
    x = np.zeros(len(m.variaveis)); X = []
    for _ in range(T):
        x = sol.c + sol.P @ x + sol.Q @ (rng.standard_normal(len(sig)) * sig)
        X.append(x)
    X = np.array(X)
    return sol, X[:, [m.idx(v) for v in M.OBSERVAVEIS]]


def test_verossimilhanca_prefere_os_desvios_verdadeiros():
    sol, Y = _simular(EV.CALIBRACAO)
    ll_ok = EV.verossimilhanca(sol, Y, M.OBSERVAVEIS, EV.CALIBRACAO)
    metade = {k: v * 0.4 for k, v in EV.CALIBRACAO.items()}
    dobro = {k: v * 2.5 for k, v in EV.CALIBRACAO.items()}
    assert np.isfinite(ll_ok)
    assert ll_ok > EV.verossimilhanca(sol, Y, M.OBSERVAVEIS, metade)
    assert ll_ok > EV.verossimilhanca(sol, Y, M.OBSERVAVEIS, dobro)


def test_choques_fixos_e_estimados():
    assert set(EV.CALIBRACAO) == set(M.CHOQUES)
    for s in EV.FIXOS:
        assert M.CHOQUES[s] == EV.CALIBRACAO[s]

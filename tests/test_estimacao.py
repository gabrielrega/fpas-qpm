"""Estimação conjunta (ADR 0046): montagem rápida das matrizes e teste DM."""
import numpy as np
import pytest

from analises import estimacao_conjunta as EC
from analises import teste_estimacao as TE
from qpm import modelo as M
from qpm import motor


@pytest.fixture(scope="module")
def cons():
    return EC.Construtor(list(EC.LIVRES))


def test_construtor_igual_a_ler_modelo(cons):
    rng = np.random.default_rng(3)
    for _ in range(3):
        vals = {p: (min(0.97, M.PARAMETROS[p] * rng.uniform(0.8, 1.2)) if EC.LIVRES[p] == "beta"
                    else M.PARAMETROS[p] * rng.uniform(0.5, 1.5)) for p in EC.LIVRES}
        a = cons.modelo([vals[p] for p in EC.LIVRES])
        b = motor.ler_modelo(vals)
        assert a.variaveis == b.variaveis and a.choques == b.choques
        for k in "ABCDk":
            assert np.allclose(getattr(a, k), getattr(b, k)), k
        assert a.params == b.params


def test_prioris_centradas_na_calibracao():
    for p, fam in EC.LIVRES.items():
        c = M.PARAMETROS[p]
        assert np.isfinite(EC.priori_param(p, c, c)), p
        if fam == "beta":
            assert EC.priori_param(p, 1.0, c) == -np.inf
        assert EC.priori_param(p, -0.1, c) == -np.inf


def test_diebold_mariano():
    rng = np.random.default_rng(0)
    e = rng.standard_normal(60)
    s, p = TE.diebold_mariano(e, e, 1)
    assert np.isnan(s) or abs(s) < 1e-9
    s, p = TE.diebold_mariano(0.3 * e, e, 2)
    assert s < 0 and p < 0.01
    assert np.isnan(TE.diebold_mariano(e[:3], e[:3], 1)[0])

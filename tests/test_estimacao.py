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


def test_rapido_igual_a_producao():
    """Redução cíclica e filtro reduzido dão os números de `qpm.motor` e da verossimilhança original."""
    from analises import estimar_variancias as EV
    from analises import rapido
    rng = np.random.default_rng(1)
    Y = rng.standard_normal((30, len(M.OBSERVAVEIS))) * 3
    Y[:10, 3] = np.nan
    for troca in ({}, {"g2": 3.2, "prem_ss": 4.0, "f_div": 0.05}):
        m = motor.ler_modelo(troca)
        a, b = motor.resolver(m), rapido.resolver(m)
        for k in ("P", "Q", "c", "J"):
            assert np.allclose(getattr(a, k), getattr(b, k), atol=1e-9), k
        la = EV.verossimilhanca(a, Y, M.OBSERVAVEIS, M.CHOQUES)
        assert rapido.verossimilhanca(b, Y, M.OBSERVAVEIS, M.CHOQUES) == pytest.approx(la, abs=1e-5)


def test_primario_de_equilibrio_derivado():
    """Com o prêmio livre, o primário de equilíbrio anda junto e a dívida fica em div_ss no longo prazo."""
    from analises import teste_nucleo_7c as N
    P0, eqs = dict(M.PARAMETROS), list(M.EQUACOES)
    with N.com_ajuste():
        c = EC.Construtor(["prem_ss", "g_ss", "aj_div"])
        m = c.modelo([4.5, 1.8, -0.5])
        assert m.params["prim_ss"] == pytest.approx(0.8 * (0.75 + 4.5 - 1.8) - 0.5)
        b = motor.ler_modelo(m.params)
        assert np.allclose(m.k, b.k) and np.allclose(m.B, b.B)
        s = motor.resolver(m)
        x = motor.projetar(s, np.zeros(len(m.variaveis)), 8000)[0][-1]
        assert x[m.idx("DIV")] == pytest.approx(M.PARAMETROS["div_ss"], abs=1e-3)
    assert M.PARAMETROS == P0 and M.EQUACOES == eqs

r"""Função de produção no hiato do QPM: duas formas de montar.

- ``estrutural``: o potencial sai dos fatores, dentro do filtro. O crescimento
  potencial é a soma da produtividade, do capital e da força de trabalho de
  tendência, e a queda do desemprego neutro eleva o nível do potencial:

  .. math:: g_t = g^A_t + \alpha g^K_t + (1-\alpha) g^L_t

  .. math:: \bar y_t = \bar y_{t-1} + g_t/4 - (1-\alpha)\lambda\,\Delta \bar u_t + \varepsilon_t

- ``sem_nuci``: igual, sem observar a utilização da capacidade;
- ``medida``: o modelo de hoje com a medida do satélite de hiato (ADR 0069)
  observada com erro persistente. Fora da amostra, a medida é refeita com os
  dados até cada origem, porque usa tendências HP.

Todas reestimadas sem a pandemia (`analises.teste_hiato_eua`), pelo método do
ADR 0046, com a regra de Taylor calibrada.

Uso: ``python -m analises.teste_funcao_producao <variante> <ate|tudo> --pasta DIR``
"""
from __future__ import annotations

import argparse
import json
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from qpm import modelo as M
from satelites.hiato import hiato_modelo as hm

from . import estimacao_conjunta as EC
from . import estimar_variancias as EV
from . import teste_curva_is as T
from .teste_hiato_eua import PANDEMIA, sem_pandemia

ESTRUTURAL = {
    "L_GDP_BAR =": ["L_GDP_BAR = L_GDP_BAR{-1} + DLA_GDP_BAR/4 - (1-alfa)*lam_u*(UNR_BAR - UNR_BAR{-1}) + SHK_L_GDP_BAR"],
    "DLA_GDP_BAR =": [
        "DLA_GDP_BAR = DLA_PTF_BAR + alfa*DLA_CAP + (1-alfa)*DLA_FT_BAR",
        "DLA_PTF_BAR = rho_g*DLA_PTF_BAR{-1} + (1-rho_g)*(1-alfa)*(g_ss-gft_ss) + SHK_DLA_GDP_BAR",
        "DLA_CAP = rho_k*DLA_CAP{-1} + (1-rho_k)*g_ss + c_k*L_GDP_GAP{-1} + SHK_DLA_CAP",
        "DLA_FT_BAR = rho_ft*DLA_FT_BAR{-1} + (1-rho_ft)*gft_ss + SHK_DLA_FT_BAR",
        "L_FT_BAR = L_FT_BAR{-1} + DLA_FT_BAR/4",
        "L_FT_GAP = rho_ftg*L_FT_GAP{-1} + SHK_L_FT_GAP",
        "L_FT = L_FT_BAR + L_FT_GAP",
    ],
}
"""Equações trocadas (pelo início) na forma estrutural."""

MEDIDA = ["HFP = L_GDP_GAP + HFP_ERRO", "HFP_ERRO = rho_hfp*HFP_ERRO{-1} + SHK_HFP"]
"""Equações acrescentadas na forma de medida."""

PAR_EST = {"alfa": 0.40, "lam_u": 1.09, "rho_k": 0.95, "c_k": 0.05, "rho_ft": 0.95, "gft_ss": 0.50, "rho_ftg": 0.60}
"""Calibração: participação do capital (a do satélite), 1/(1−u) com u = 8%, persistências, resposta do capital ao hiato e crescimento de longo prazo da força de trabalho, % a.a."""
CHO_EST = {"SHK_DLA_CAP": 0.20, "SHK_DLA_FT_BAR": 0.20, "SHK_L_FT_GAP": 0.40}
"""Desvios novos da forma estrutural (centro da priori)."""
PAR_MED, CHO_MED = {"rho_hfp": 0.60}, {"SHK_HFP": 1.00}

VARIANTES = {
    "estrutural": {"obs": ["UNR", "NUCI", "DLA_CAP", "L_FT"], "livres": {"tau1": "beta", "tau2": "gama", "kappa": "gama", "rho_k": "beta", "c_k": "gama", "rho_ftg": "beta"},
                   "choques": ["SHK_UNR_GAP", "SHK_UNR_BAR", "SHK_NUCI", "SHK_NUCI_BAR", *CHO_EST]},
    "sem_nuci": {"obs": ["UNR", "DLA_CAP", "L_FT"], "livres": {"tau1": "beta", "tau2": "gama", "rho_k": "beta", "c_k": "gama", "rho_ftg": "beta"},
                 "choques": ["SHK_UNR_GAP", "SHK_UNR_BAR", *CHO_EST]},
    "medida": {"obs": ["HFP"], "livres": {"rho_hfp": "beta"}, "choques": ["SHK_HFP"]},
}
"""Variante: observáveis, parâmetros (com a família da priori) e desvios liberados."""


@contextmanager
def modelo(variante):
    """Troca equações, parâmetros, choques e observáveis de `qpm.modelo`.

    Parameters
    ----------
    variante : str
        Chave de `VARIANTES`.
    """
    v = VARIANTES[variante]
    antes = (list(M.EQUACOES), dict(M.PARAMETROS), dict(M.CHOQUES), list(M.OBSERVAVEIS), dict(EV.CALIBRACAO),
             dict(EC.LIVRES), dict(EC.CENTROS))
    try:
        if variante == "medida":
            M.EQUACOES.extend(MEDIDA); par, cho = PAR_MED, CHO_MED
        else:
            novas = []
            for e in M.EQUACOES:
                novas += next((ESTRUTURAL[k] for k in ESTRUTURAL if e.startswith(k)), [e])
            M.EQUACOES[:] = novas
            par, cho = PAR_EST, CHO_EST
        M.PARAMETROS.update(par); M.CHOQUES.update(cho); EV.CALIBRACAO.update(cho)
        M.OBSERVAVEIS[:] = M.OBSERVAVEIS + v["obs"]
        EC.LIVRES.update(v["livres"]); EC.CENTROS.update({p: M.PARAMETROS[p] for p in v["livres"]})
        yield v
    finally:
        M.EQUACOES[:] = antes[0]; M.OBSERVAVEIS[:] = antes[3]
        for d, a in zip((M.PARAMETROS, M.CHOQUES, EV.CALIBRACAO, EC.LIVRES, EC.CENTROS), (antes[1], antes[2], *antes[4:])):
            d.clear(); d.update(a)


def acrescentar(base):
    """Base com o capital e a força de trabalho.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral do QPM.

    Returns
    -------
    pandas.DataFrame
        Com ``K`` (nível), ``OCUP`` (mil pessoas), ``DLA_CAP`` (crescimento do
        capital, tri anualizado, %) e ``L_FT`` (100·log da força de trabalho).
    """
    f, _ = hm.fatores()
    b = base.drop(columns=["K", "OCUP"], errors="ignore").join(f)
    b["DLA_CAP"] = 400 * np.log(f["K"]).diff().reindex(b.index)
    b["L_FT"] = 100 * (np.log(b["OCUP"]) - np.log(1 - b["UNR"] / 100))
    b["HFP"] = hm.funcao_producao(b).reindex(b.index)
    return b


def mascarar(b):
    """Apaga a pandemia nas observáveis do produto e dos fatores.

    Parameters
    ----------
    b : pandas.DataFrame
        Saída de `acrescentar`.

    Returns
    -------
    pandas.DataFrame
    """
    b = sem_pandemia(b)
    b.loc[b.index.isin(PANDEMIA), ["UNR", "NUCI", "L_FT", "DLA_CAP", "HFP"]] = np.nan
    return b


def estimar(base, variante, ate=None, incerteza=False):
    """Estimação conjunta de uma variante.

    Parameters
    ----------
    base : pandas.DataFrame
        Saída de `acrescentar`.
    variante : str
        Chave de `VARIANTES`.
    ate : str, optional
        Último trimestre da amostra.
    incerteza : bool, default False
        Calcular o desvio a posteriori.

    Returns
    -------
    dict
        Saída de `analises.estimacao_conjunta.estimar`.
    """
    if variante == "medida" and ate:
        base = base.copy()
        base["HFP"] = hm.funcao_producao(base.loc[:pd.Period(ate, freq="Q")]).reindex(base.index)
    with modelo(variante) as v:
        livres = [p for p in EC.LIVRES if p not in ("g1", "g2", "g3")]
        fixos = [s for s in EV.FIXOS if s not in v["choques"]]
        return EC.estimar(mascarar(base), ate, livres=livres, fixos_choques=fixos, incerteza=incerteza)


def main(argv=None):
    """Linha de comando: estima uma variante e grava o JSON.

    Parameters
    ----------
    argv : list of str, optional
        Variante, fim da amostra e ``--pasta``.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("variante", choices=list(VARIANTES))
    ap.add_argument("ate")
    ap.add_argument("--pasta", default="/tmp/b3")
    a = ap.parse_args(argv)
    v, base = T.ler_base()
    r = estimar(acrescentar(base), a.variante, None if a.ate == "tudo" else a.ate, incerteza=a.ate == "tudo")
    r.update(variante=a.variante, base=str(v))
    Path(a.pasta).mkdir(parents=True, exist_ok=True)
    Path(a.pasta, f"{a.variante}_{a.ate}.json").write_text(json.dumps(r, indent=1))
    print(a.variante, a.ate, r["convergiu"], r["segundos"], "s")


if __name__ == "__main__":
    main()

"""Fase 7C: r − g e regra de Taylor estimados, fora da amostra (ADRs 0065 e 0066).

Sete especificações do núcleo, todas estimadas do mesmo jeito
(`analises.estimacao_conjunta`, prioris na calibração anterior à 1.18.0):

* ``base``: a da 1.18.0, com os estados estacionários e a Taylor calibrados;
* ``rg``: mais o prêmio de longo prazo (``prem_ss``), o crescimento potencial de
  longo prazo (``g_ss``) e a reação do primário à dívida (``f_div``), com o
  primário de equilíbrio derivado deles;
* ``rg_aj``: mais o ajuste médio da dívida (``aj_div``): o que a conta de r − g
  com a Selic deixa de explicar em média (taxa implícita abaixo da Selic,
  deflator acima do IPCA, ajustes patrimoniais);
* ``aj``: só o ajuste médio da dívida, sem mexer no juro neutro nem no
  crescimento de longo prazo;
* três com ``_taylor``: mais ``g1``, ``g2`` e ``g3``.

A avaliação é recursiva: os parâmetros de cada origem vêm de uma amostra que
termina nela ou antes (reestimação a cada dois anos), nas origens
2012T4–2025T3, sem alvos em 2020T1–2021T2. Os dados são os finais, não os de
tempo real.

Uso: ``python -m analises.teste_nucleo_7c estimar --pasta <dir>`` e depois
``python -m analises.teste_nucleo_7c avaliar --pasta <dir>``
"""
from __future__ import annotations

import argparse
import contextlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from qpm import modelo as M
from qpm import motor, rodada

from . import estimacao_conjunta as EC
from . import teste_borda as TB
from . import teste_curva_is as T
from . import teste_estimacao as TE
from . import teste_inflacao as TI

TAYLOR = ["g1", "g2", "g3"]
NUCLEO = [p for p in EC.LIVRES if p not in TAYLOR]
RG = ["prem_ss", "g_ss", "f_div"]
ESPECS = {
    "base": NUCLEO, "rg": NUCLEO + RG, "rg_aj": NUCLEO + RG + ["aj_div"],
    "aj": NUCLEO + ["aj_div"],
    "base_taylor": NUCLEO + TAYLOR, "rg_taylor": NUCLEO + RG + TAYLOR,
    "rg_aj_taylor": NUCLEO + RG + ["aj_div"] + TAYLOR,
}
"""Parâmetros livres de cada especificação."""
CORTES = ["2012Q4", "2014Q4", "2016Q4", "2018Q4", "2020Q4", "2022Q4", "2024Q4"]
"""Fim da amostra de cada reestimação."""
H = [1, 4, 8]
"""Horizontes avaliados, trimestres."""
VARS = {"ipca": "IPCA 4 tri", "selic": "Selic", "pib": "PIB 4 tri", "prim": "Primário 12m", "div": "Dívida bruta"}


@contextlib.contextmanager
def com_ajuste():
    """Modelo com o termo ``aj_div`` na dívida e no primário de equilíbrio.

    Troca `qpm.modelo` e `estimacao_conjunta.DERIVADOS` e restaura no fim. Com
    ``aj_div`` = 0 é o modelo em uso.
    """
    eqs, P0, d0 = list(M.EQUACOES), dict(M.PARAMETROS), dict(EC.DERIVADOS)
    try:
        if "aj_div" not in M.PARAMETROS:
            i = [k for k, e in enumerate(M.EQUACOES) if e.startswith("DIV =")][0]
            M.EQUACOES[i] = M.EQUACOES[i].replace("+ SHK_DIV", "+ aj_div/4 + SHK_DIV")
            M.PARAMETROS["aj_div"] = 0.0
            EC.DERIVADOS["prim_ss"] += " + aj_div"
        yield
    finally:
        M.EQUACOES[:] = eqs
        M.PARAMETROS.clear(); M.PARAMETROS.update(P0)
        EC.DERIVADOS.clear(); EC.DERIVADOS.update(d0)


def _estimar(arg):
    nome, corte, pasta = arg
    arq = Path(pasta) / f"{nome}__{corte}.json"
    if not arq.exists():
        _, base = T.ler_base()
        with com_ajuste():
            r = EC.estimar(base, None if corte == "tudo" else corte, livres=ESPECS[nome])
        arq.write_text(json.dumps(r, indent=1, ensure_ascii=False))
    return nome, corte


def projecoes(base, sol, desvios, origens):
    """Projeções pseudo-OOS com a borda típica.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    sol : qpm.motor.Solucao
        Solução.
    desvios : dict
        Desvios dos choques usados no filtro.
    origens : list of pandas.Period
        Origens.

    Returns
    -------
    pandas.DataFrame
        ``origem``, ``h``, ``alvo`` e as variáveis de `VARS` (% e % do PIB).
    """
    m, reg = sol.modelo, []
    pct = lambda x: float(np.expm1(x / 100) * 100)
    for o in origens:
        t = base.index.get_loc(o)
        f = rodada.filtrar(sol, base.iloc[: t + 1], TB.linhas_borda(base, t, "tipica"), desvios=desvios)
        X, _ = motor.projetar(sol, f["xs"][-1], max(H), borda=f["borda"] if len(f["borda"]) else None)
        for h in H:
            if t + h < len(base):
                g = lambda v: X[h - 1, m.idx(v)]
                reg.append({"origem": o, "h": h, "alvo": base.index[t + h], "ipca": pct(g("D4L_CPI")),
                            "selic": pct(g("RS")), "pib": float(g("D4L_GDP")), "prim": float(g("PRIM_T")),
                            "div": float(g("DIV"))})
    return pd.DataFrame(reg)


def recursivo(base, pasta, nome):
    """Projeções de uma especificação, com os parâmetros da última reestimação até cada origem.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    pasta : str or pathlib.Path
        Pasta com os JSON das estimações.
    nome : str
        Entrada de `ESPECS`.

    Returns
    -------
    pandas.DataFrame
        Como `projecoes`.
    """
    fora, P = set(T.COVID), []
    ult = pd.Period("2025Q3", freq="Q")
    for i, c in enumerate(CORTES):
        a = pd.Period(c, freq="Q")
        z = pd.Period(CORTES[i + 1], freq="Q") - 1 if i + 1 < len(CORTES) else ult
        r = json.loads((Path(pasta) / f"{nome}__{c}.json").read_text())
        sol = motor.resolver(motor.ler_modelo(r["parametros"]))
        P.append(projecoes(base, sol, r["desvios"], [o for o in pd.period_range(a, z, freq="Q") if o not in fora]))
    return pd.concat(P, ignore_index=True)


def tabela(P, base, ref, desde=None):
    """RMSE, viés e Diebold-Mariano contra uma referência.

    Parameters
    ----------
    P : dict of pandas.DataFrame
        Projeções por especificação.
    base : pandas.DataFrame
        Base trimestral.
    ref : str
        Especificação de referência.
    desde : str, optional
        Primeira origem.

    Returns
    -------
    pandas.DataFrame
        ``var``, ``h``, ``espec``, ``rmse``, ``vies``, ``p`` e ``n``.
    """
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    real["prim"], real["div"] = base["PRIM_T"], base["DIV"]
    corta = lambda d: d if desde is None else d[d["origem"] >= pd.Period(desde, freq="Q")]
    lin = []
    for var in VARS:
        for h in H:
            e0 = TE.erros_por_alvo(corta(P[ref]), real, var, var, h)
            for n, d in P.items():
                e = TE.erros_por_alvo(corta(d), real, var, var, h).reindex(e0.index)
                p = np.nan if n == ref or len(e) < 2 * h + 2 else TE.diebold_mariano(e, e0, h)[1]
                lin.append({"var": var, "h": h, "espec": n, "rmse": np.sqrt(np.mean(e**2)), "vies": np.mean(e),
                            "p": p, "n": len(e)})
    return pd.DataFrame(lin)


def longo_prazo(base, sol, desvios, anos=(5, 10, 20, 50)):
    """Dívida, primário, neutro e Selic no longo prazo, a partir do último trimestre.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral.
    sol : qpm.motor.Solucao
        Solução.
    desvios : dict
        Desvios dos choques usados no filtro.
    anos : tuple of int
        Horizontes, em anos.

    Returns
    -------
    dict
        Por horizonte: ``DIV``, ``PRIM`` (% do PIB), ``RR_BAR`` e ``RS`` (contínua); e
        ``raiz``, a maior raiz menor que 1.
    """
    m = sol.modelo
    xs = motor.kalman(sol, base[M.OBSERVAVEIS].to_numpy(float), M.OBSERVAVEIS, desvios=desvios)
    X, _ = motor.projetar(sol, xs[-1], 4 * max(anos))
    ev = np.abs(np.linalg.eigvals(sol.P))
    return {**{a: {v: round(float(X[4 * a - 1, m.idx(v)]), 1) for v in ("DIV", "PRIM", "RR_BAR", "RS")} for a in anos},
            "raiz": round(float(ev[ev < 1 - 1e-5].max()), 4)}


def projecao_atual(sol, desvios, choque=1.0):
    """Projeção sem tunes a partir da última vintage e resposta da Selic a um choque no núcleo.

    Parameters
    ----------
    sol : qpm.motor.Solucao
        Solução.
    desvios : dict
        Desvios dos choques usados no filtro.
    choque : float
        Choque na Phillips do núcleo, p.p. anualizados em um trimestre.

    Returns
    -------
    dict
        IPCA, Selic (média do 4º trimestre, % a.a.), PIB (4º tri contra 4º tri),
        dívida, primário e neutro por ano, hiato do último trimestre e a alta
        máxima da Selic depois do choque (p.p.).
    """
    v, base = T.ler_base()
    b = pd.read_csv(T.RAIZ / "vintages" / v / "borda.csv", index_col=0)
    b.index = pd.PeriodIndex(b.index, freq="Q")
    f = rodada.filtrar(sol, base, b, desvios=desvios)
    X, _ = motor.projetar(sol, f["xs"][-1], 24, borda=f["borda"] if len(f["borda"]) else None)
    m, idx = sol.modelo, pd.period_range(base.index[-1] + 1, periods=24, freq="Q")
    d = pd.DataFrame(X, index=idx, columns=m.variaveis)
    pct = lambda x: round(float(np.expm1(x / 100) * 100), 2)
    out = {"hiato 3T26": round(float(f["xs"][-1][m.idx("L_GDP_GAP")]), 2)}
    for a in (2027, 2028, 2029, 2030):
        q = d.loc[pd.Period(f"{a}Q4", freq="Q")]
        out.update({f"IPCA {a}": pct(q["D4L_CPI"]), f"Selic {a}": pct(q["RS"]), f"PIB {a}": round(float(q["D4L_GDP"]), 2)})
    out.update({"neutro 2030": pct(q["RR_BAR"]), "dívida 2030": round(float(q["DIV"]), 1), "primário 2030": round(float(q["PRIM"]), 2)})
    e, x, s = sol.Q[:, m.choques.index("SHK_DLA_CPIX")] * choque, np.zeros(len(m.variaveis)), []
    for k in range(16):
        x = sol.P @ x + (e if k == 0 else 0)
        s.append(x[m.idx("RS")])
    out["pico da Selic após choque de 1 p.p."] = round(float(max(s)), 2)
    return out


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_nucleo_7c``.

    Parameters
    ----------
    argv : list of str, optional
        ``estimar`` ou ``avaliar``; ``--pasta`` (JSON das estimações) e
        ``--processos``.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("acao", choices=["estimar", "avaliar"])
    ap.add_argument("--pasta", required=True)
    ap.add_argument("--processos", type=int, default=2)
    a = ap.parse_args(argv)
    Path(a.pasta).mkdir(parents=True, exist_ok=True)
    if a.acao == "estimar":
        tarefas = [(n, c, a.pasta) for c in ["tudo"] + CORTES[::-1] for n in ESPECS]
        with ProcessPoolExecutor(a.processos) as ex:
            for n, c in ex.map(_estimar, tarefas):
                print(n, c, flush=True)
        return
    v, base = T.ler_base()
    print(f"Base {v}")
    tudo = {n: json.loads((Path(a.pasta) / f"{n}__tudo.json").read_text()) for n in ESPECS}
    print("\nAmostra inteira")
    print(pd.DataFrame({n: {**r["parametros"], "ll": r["ll"], "lp": r["lp"], "convergiu": float(r["convergiu"])}
                        for n, r in tudo.items()}).round(3).to_string())
    with com_ajuste():
        for n in ESPECS:
            pr = [json.loads((Path(a.pasta) / f"{n}__{c}.json").read_text())["parametros"] for c in CORTES]
            print(n, "por corte:", {k: [round(x[k], 3) for x in pr] for k in RG + ["aj_div", "prim_ss"] + TAYLOR if k in pr[0]})
            print("  longo prazo:", longo_prazo(base, motor.resolver(motor.ler_modelo(tudo[n]["parametros"])), tudo[n]["desvios"]))
        A = {"em uso": projecao_atual(motor.resolver(motor.ler_modelo()), dict(M.CHOQUES))}
        A.update({n: projecao_atual(motor.resolver(motor.ler_modelo(r["parametros"])), r["desvios"]) for n, r in tudo.items()})
        print("\nProjeção de hoje, sem tunes"); print(pd.DataFrame(A).to_string())
        P = {n: recursivo(base, a.pasta, n) for n in ESPECS}
    for rot, desde in (("2012T4–2025T3", None), ("2022T4–2025T3", "2022Q4")):
        t = tabela(P, base, "base", desde)
        print(f"\nOrigens {rot}, contra a base")
        for var in VARS:
            q = t[t["var"] == var].pivot(index="espec", columns="h", values=["rmse", "vies", "p"]).reindex(list(ESPECS))
            print(f"{VARS[var]} (n = {t[t['var'] == var].groupby('h')['n'].first().tolist()})"); print(q.round(2).to_string())


if __name__ == "__main__":
    main()

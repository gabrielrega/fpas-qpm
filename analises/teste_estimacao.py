"""Janela reservada: calibração contra a estimação conjunta (ADR 0046).

Os parâmetros estimados com dados até 2022T4 (`analises.estimacao_conjunta`)
são avaliados fora da amostra de estimação, nas origens 2022T4–2025T3 (alvos
até o último trimestre da base), contra a calibração em uso, o AR(1) da
inflação trimestral e o Focus 12 meses. A calibração foi escolhida olhando
erros até 2024T4 (ADR 0013 e seguintes), então a comparação a favorece.

Diebold-Mariano com a correção de Harvey, Leybourne e Newbold (perda
quadrática, variância HAC com h − 1 defasagens).

Uso: ``python -m analises.teste_estimacao --estimado arquivo.json``
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from qpm import modelo as M
from qpm import motor

from . import teste_cunha as TC
from . import teste_curva_is as T
from . import teste_inflacao as TI

H = [1, 2, 4, 8]
"""Horizontes avaliados, em trimestres depois da origem."""


def diebold_mariano(e1, e2, h):
    """Teste de Diebold-Mariano (perda quadrática) com a correção HLN.

    Parameters
    ----------
    e1, e2 : array_like
        Erros de previsão dos dois modelos, nos mesmos alvos (p.p.).
    h : int
        Horizonte (trimestres): a variância usa h − 1 defasagens.

    Returns
    -------
    tuple of float
        Estatística (negativa = o primeiro erra menos) e valor-p bilateral
        (t de Student com n − 1 graus de liberdade); NaN com menos de 4 pares.
    """
    d = np.asarray(e1, float) ** 2 - np.asarray(e2, float) ** 2
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 4:
        return np.nan, np.nan
    dc = d - d.mean()
    g = [dc @ dc / n] + [dc[k:] @ dc[:-k] / n for k in range(1, h)]
    v = (g[0] + 2 * sum(g[1:])) / n
    if v <= 0:
        return np.nan, np.nan
    hln = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    s = hln * d.mean() / np.sqrt(v)
    return float(s), float(2 * stats.t.sf(abs(s), n - 1))


def erros_por_alvo(df, real, col, alvo_col, h):
    """Erros (previsto − realizado) de um horizonte, indexados pelo alvo.

    Parameters
    ----------
    df : pandas.DataFrame
        Projeções com ``h``, ``alvo`` e `col`.
    real : pandas.DataFrame
        Realizados por trimestre, com `alvo_col`.
    col, alvo_col : str
        Colunas da projeção e do realizado.
    h : int
        Horizonte.

    Returns
    -------
    pandas.Series
        Erros em p.p., índice no trimestre-alvo, sem 2020T1–2021T2.
    """
    d = df[df["h"] == h].set_index("alvo")[col]
    e = d - real[alvo_col].reindex(d.index)
    return e[~e.index.isin(T.COVID)].dropna()


def main(argv=None):
    """Linha de comando: ``python -m analises.teste_estimacao``.

    Parameters
    ----------
    argv : list of str, optional
        ``--estimado``: um ou mais JSON de `analises.estimacao_conjunta`
        (estimados até 2022T4; o rótulo é o nome do arquivo, e o primeiro é o
        comparado com a calibração no teste DM); ``--borda``: ``sem`` ou
        ``tipica`` (padrão).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--estimado", required=True, nargs="+")
    ap.add_argument("--borda", default="tipica")
    a = ap.parse_args(argv)
    ests = {Path(f).stem: json.load(open(f)) for f in a.estimado}
    est = next(iter(ests.values()))
    v, base = T.ler_base()
    origens = [o for o in pd.period_range("2022Q4", "2025Q3", freq="Q") if o in base.index]
    real = TI.realizados(base)
    real["pib"] = base["L_GDP"] - base["L_GDP"].shift(4)
    focus12 = np.expm1(base["E12"] / 100) * 100
    B = TI.benchmarks(base, origens, focus12)
    sol_c = motor.resolver(motor.ler_modelo())
    P = {"calibrado": TC.projecoes(base, sol_c, M.CHOQUES, origens, a.borda)}
    for nome, e in ests.items():
        sol_e = motor.resolver(motor.ler_modelo(e["parametros"]))
        P[nome] = TC.projecoes(base, sol_e, e["desvios"], origens, a.borda)
    primeiro = next(iter(ests))
    print(f"Base {v}; estimação {est['amostra'][0]}–{est['amostra'][1]}; origens "
          f"{origens[0]}–{origens[-1]}; borda {a.borda}\n")
    for var, rot, bench in [("ipca", "IPCA 4 trimestres", {"AR(1) tri": "ar1_ipca", "Focus 12m": "focus_ipca"}),
                            ("selic", "Selic", {"passeio aleatório": "pa_selic"}),
                            ("pib", "PIB 4 trimestres", {})]:
        linhas, vies, dm = {}, {}, {}
        for n, p in P.items():
            linhas[n] = {h: np.sqrt(np.mean(erros_por_alvo(p, real, var, var, h) ** 2)) for h in H}
            vies[n] = {h: np.mean(erros_por_alvo(p, real, var, var, h)) for h in H}
        for n, c in bench.items():
            linhas[n] = {h: np.sqrt(np.mean(erros_por_alvo(B, real, c, var, h) ** 2))
                         if c in B else np.nan for h in H}
        for h in H:
            e1 = erros_por_alvo(P[primeiro], real, var, var, h)
            e2 = erros_por_alvo(P["calibrado"], real, var, var, h).reindex(e1.index)
            if max(np.abs(e1).max(), np.abs(e2).max()) < 1e-3 or len(e1) < 2 * h:
                dm[h] = "n/d"
            else:
                dm[h] = "%.2f (p=%.2f, n=%d)" % (*diebold_mariano(e1, e2, h), len(e1))
        fmt = lambda d: pd.DataFrame(d).T.reindex(columns=H).rename(columns=lambda h: f"h={h}").round(2).to_string()
        print(f"{rot} — RMSE (p.p.)"); print(fmt(linhas))
        print(f"{rot} — viés médio (previsto − realizado, p.p.)"); print(fmt({n: vies[n] for n in P}))
        print(f"DM {primeiro} × calibrado (negativo = estimado erra menos): "
              + "; ".join(f"h={h}: {s}" for h, s in dm.items()) + "\n")


if __name__ == "__main__":
    main()

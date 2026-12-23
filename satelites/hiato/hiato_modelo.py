r"""Modelo do satélite de conjunto de estimativas do hiato do produto.

Seis medidas do hiato (%), todas a partir da base trimestral da vintage mais
recente do QPM:

* **QPM**: o filtro do modelo com as observáveis de produção
  (`qpm.modelo.OBSERVAVEIS`);
* **QPM multivariado**: o mesmo filtro com desemprego e utilização da
  capacidade observados (`qpm.modelo.OBSERVAVEIS_MV`, ADR 0012);
* **HP**: filtro de Hodrick-Prescott (λ = 1.600) no log do PIB;
* **Utilização da capacidade**: desvio da NUCI (FGV) da média, na escala do
  hiato pela regressão no hiato HP;
* **Desemprego**: desvio da desocupação da tendência HP, na escala do hiato
  pela regressão no hiato HP (Okun);
* **Função de produção**: PIB contra o produto com os fatores no uso normal
  (ADR 0069), com :math:`\alpha = 0{,}4`:

  .. math:: Y = A\,(K\,NUCI)^{\alpha}\,[PEA\,(1-u)]^{1-\alpha}

  O potencial usa a NUCI média, a desocupação, a força de trabalho e a
  produtividade nas tendências HP. O capital é o estoque líquido
  do Ipea, prolongado pela FBCF em volume (ADR 0073).

A avaliação mede, para cada medida calculada só com os dados até cada origem
(na hora), o erro ao prever a variação do núcleo da inflação nos 4 trimestres
seguintes, contra a média histórica dessa variação, e a revisão entre a
medida na hora e a final.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MEDIDAS = {"qpm": "QPM", "qpm_mv": "QPM multivariado", "hp": "Filtro HP", "nuci": "Utilização da capacidade",
           "desemprego": "Desemprego (Okun)", "funcao": "Função de produção"}
"""Medidas: chave → nome."""

LAMBDA = 1600
"""Suavização do filtro HP (trimestral)."""

ALFA = 0.4
"""Participação do capital na função de produção."""

IPEA_CAPITAL = "DIMAC12_CF_ELC_TOT12"
"""Ipeadata: estoque líquido de capital fixo, total, mensal, R$ constantes."""

DEPRECIACAO = 0.05
"""Depreciação do capital, ao ano."""

CAPITAL_PIB = 2.7
"""Capital inicial (1996T1), em PIBs anuais."""

FBCF_PIB = 0.203
"""Investimento como fração do PIB no ano-base dos índices (1995)."""

INICIO_OOS = "2010Q4"
"""Primeira origem da avaliação."""

COVID = ("2020Q1", "2021Q4")
"""Trimestres fora da avaliação (origem ou alvo)."""


def ler_base(arq):
    """Base trimestral de uma vintage.

    Parameters
    ----------
    arq : pathlib.Path
        ``vintages/<v>/base.csv``.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral (``PeriodIndex``); usa ``L_GDP`` (100·log do PIB),
        ``UNR`` (desocupação dessazonalizada, %), ``NUCI`` (%), ``DLA_CPIX``
        (núcleo, tri anualizado, %) e as observáveis do QPM.
    """
    b = pd.read_csv(arq, index_col=0)
    b.index = pd.PeriodIndex(b.index.astype(str), freq="Q")
    return b


def capital(fbcf, pib):
    """Estoque de capital por inventário perpétuo.

    Parameters
    ----------
    fbcf, pib : pandas.Series
        Índices trimestrais dessazonalizados (média de 1995 = 100), desde
        1996T1.

    Returns
    -------
    pandas.Series
        Capital no fim do trimestre, em PIBs anuais de 1995.
    """
    dq = 1 - (1 - DEPRECIACAO) ** 0.25
    k, out = CAPITAL_PIB * float(pib.iloc[0]) / 100, []
    for i in fbcf:
        k = (1 - dq) * k + FBCF_PIB * float(i) / 400
        out.append(k)
    return pd.Series(out, index=fbcf.index)


def estoque_ipea(mensal, inventario):
    """Estoque de capital do Ipea por trimestre, prolongado pelo inventário.

    Parameters
    ----------
    mensal : pandas.Series
        Estoque líquido de capital fixo, total, R$ constantes, mensal.
    inventario : pandas.Series
        Saída de `capital`: dá o crescimento dos trimestres que o Ipea ainda
        não publicou.

    Returns
    -------
    pandas.Series
        Trimestral, na unidade de `mensal`.
    """
    g = mensal.groupby(pd.DatetimeIndex(mensal.index).to_period("Q")).agg(["last", "count"])
    k = g["last"][g["count"] == 3]
    u = k.index[-1]
    dep = inventario.index[inventario.index > u]
    return pd.concat([k, k[u] * inventario[dep] / inventario[u]])


def fatores():
    """Capital e pessoas ocupadas, com cópia local.

    Returns
    -------
    dados : pandas.DataFrame
        Trimestral: ``K`` (estoque do Ipea, `estoque_ipea`; sem ele, saída
        de `capital`) e ``OCUP`` (ocupados da PNAD
        Contínua, mil pessoas, dessazonalizados, desde 2012).
    fontes : dict
        Fonte efetiva de cada série.
    """
    from statsmodels.tsa.seasonal import STL

    from fpas import dados as D

    q = lambda s: s.set_axis(pd.DatetimeIndex(s.index).to_period("Q"))  # noqa: E731
    # cópias próprias: as dos outros blocos começam depois de 1996
    i, f1 = D.com_copia("capital_fbcf", lambda: D.sgs(22113, "01/01/1996"), "BCB SGS 22113")
    y, f2 = D.com_copia("capital_pib", lambda: D.sgs(22109, "01/01/1996"), "BCB SGS 22109")
    o, f3 = D.serie_sgs(24379, "01/01/2012")
    g = o.groupby(pd.DatetimeIndex(o.index).to_period("Q")).agg(["last", "count"])
    lo = np.log(g["last"][g["count"] == 3].astype(float))      # o trimestre móvel que fecha no trimestre
    lo = lo - STL(lo.to_numpy(), period=4, robust=True).fit().seasonal
    k = capital(q(i), q(y))
    try:
        ip, f4 = D.serie_ipeadata(IPEA_CAPITAL)
        k = estoque_ipea(ip, k)
    except Exception as e:  # noqa: BLE001
        f4 = f"inventário perpétuo da FBCF (Ipeadata indisponível: {e})"
    return pd.DataFrame({"K": k, "OCUP": np.exp(lo)}), {"FBCF": f1, "PIB": f2, "Ocupados": f3, "Capital": f4}


def funcao_producao(d, alfa=ALFA):
    """Hiato pela função de produção.

    Antes de 2012 não há ocupação nacional: a força de trabalho recua pelo
    crescimento médio dos trimestres observados. Só a tendência da
    produtividade depende dela, e a escolha quase não muda o hiato.

    Parameters
    ----------
    d : pandas.DataFrame
        ``L_GDP`` (100·log), ``UNR`` e ``NUCI`` (%), ``K`` e ``OCUP``
        (`fatores`).
    alfa : float, default `ALFA`
        Participação do capital.

    Returns
    -------
    pandas.Series
        %.
    """
    d = d.dropna(subset=["L_GDP", "UNR", "NUCI", "K"])
    u = d["UNR"] / 100
    pea = np.log(d["OCUP"].astype(float)) - np.log(1 - u)
    ob = pea.dropna()
    g = (ob.iloc[-1] - ob.iloc[0]) / (len(ob) - 1) if len(ob) >= 8 else 0.003
    ref, i0 = (ob.iloc[0], d.index.get_loc(ob.index[0])) if len(ob) else (0.0, 0)
    pea = pea.where(pea.notna(), ref + g * (np.arange(len(d)) - i0))
    y, k, nu = d["L_GDP"] / 100, np.log(d["K"]), np.log(d["NUCI"] / 100)
    a = y - alfa * (k + nu) - (1 - alfa) * (pea + np.log(1 - u))
    pot = hp(a) + alfa * (k + np.log(d["NUCI"].mean() / 100)) + (1 - alfa) * (hp(pea) + np.log(1 - hp(u)))
    return 100 * (y - pot)


def hp(y, lam=LAMBDA):
    """Tendência do filtro HP (bilateral).

    Parameters
    ----------
    y : array_like
        Série sem lacunas.
    lam : float, default `LAMBDA`
        Suavização.

    Returns
    -------
    numpy.ndarray
        Tendência, na unidade de `y`.
    """
    y = np.asarray(y, float)
    n = len(y)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = [1, -2, 1]
    return np.linalg.solve(np.eye(n) + lam * D.T @ D, y)


def medidas(b, sol=None, ate=None):
    """As medidas do hiato com os dados até `ate`.

    Parameters
    ----------
    b : pandas.DataFrame
        Saída de `ler_base`; com ``K`` e ``OCUP`` (`fatores`), inclui a
        função de produção.
    sol : qpm.motor.Solucao, optional
        Solução do QPM (resolvida se não vier).
    ate : pandas.Period, optional
        Último trimestre usado (padrão, o último com PIB).

    Returns
    -------
    pandas.DataFrame
        Índice trimestral até `ate`, uma coluna por medida de `MEDIDAS`, %.
    """
    from qpm import modelo as M
    from qpm import motor

    sol = sol or motor.resolver(motor.ler_modelo())
    ate = ate or b["L_GDP"].dropna().index[-1]
    d = b.loc[:ate]
    ig = sol.modelo.idx("L_GDP_GAP")
    out = pd.DataFrame(index=d.index)
    for k, obs in (("qpm", M.OBSERVAVEIS), ("qpm_mv", M.OBSERVAVEIS_MV)):
        out[k] = motor.kalman(sol, d.reindex(columns=obs).to_numpy(float), obs)[:, ig]
    y = d["L_GDP"].dropna()
    out["hp"] = pd.Series(y.values - hp(y.values), index=y.index)
    nu = d["NUCI"].dropna()
    z = (nu - nu.mean()).reindex(out.index)
    ok = z.notna() & out["hp"].notna()
    out["nuci"] = z * float(np.polyfit(z[ok], out["hp"][ok], 1)[0])
    u = d["UNR"].dropna()
    ug = pd.Series(u.values - hp(u.values), index=u.index).reindex(out.index)
    ok = ug.notna() & out["hp"].notna()
    out["desemprego"] = ug * float(np.polyfit(ug[ok], out["hp"][ok], 1)[0])
    if "K" in d:
        out["funcao"] = funcao_producao(d)
    return out[[k for k in MEDIDAS if k in out]]


def _covid(q):
    return pd.Period(COVID[0], freq="Q") <= q <= pd.Period(COVID[1], freq="Q")


def avaliar(b, sol=None, inicio=INICIO_OOS):
    """Hiato na hora: previsão do núcleo e revisão, por medida.

    Em cada origem ``t``, calcula as medidas só com os dados até ``t`` e
    estima, com os alvos já conhecidos em ``t``, a regressão da variação do
    núcleo em 4 trimestres (``π4_{s+4} − π4_s``, núcleo em 12 meses
    aproximado pela média de 4 trimestres) no hiato na hora de ``s``; prevê
    para ``t``. Referência: a média histórica da variação.

    Parameters
    ----------
    b : pandas.DataFrame
        Saída de `ler_base`.
    sol : qpm.motor.Solucao, optional
        Solução do QPM.
    inicio : str, default `INICIO_OOS`
        Primeira origem.

    Returns
    -------
    dict
        ``tabela``: linhas (medida, RMSE, RMSE da média, p de
        Diebold-Mariano, revisão RMS na hora contra a final, correlação
        com a final, origens); ``na_hora`` (DataFrame das medidas na hora).
    """
    from fpas import avaliacao as fav
    from qpm import motor

    sol = sol or motor.resolver(motor.ler_modelo())
    ult = b["L_GDP"].dropna().index[-1]
    final = medidas(b, sol)
    pi4 = b["DLA_CPIX"].rolling(4).mean()
    alvo = pi4.shift(-4) - pi4
    origens = [o for o in pd.period_range(pd.Period(inicio, freq="Q") - 12, ult, freq="Q") if not _covid(o)]
    hora = pd.DataFrame({o: medidas(b, sol, o).loc[o] for o in origens}).T
    lin = []
    for k in final:
        E, R, rev = [], [], []
        for t in hora.index:
            if t < pd.Period(inicio, freq="Q"):
                continue
            rev.append(hora.loc[t, k] - final.loc[t, k])
            if not np.isfinite(alvo.get(t, np.nan)) or _covid(t + 4):
                continue
            tr = [s for s in hora.index if s + 4 <= t and np.isfinite(alvo.get(s, np.nan)) and not _covid(s + 4)]
            if len(tr) < 12:
                continue
            x = hora.loc[tr, k].to_numpy(float)
            y = alvo.loc[tr].to_numpy(float)
            bb = np.polyfit(x, y, 1)
            E.append(bb[0] * hora.loc[t, k] + bb[1] - alvo[t])
            R.append(y.mean() - alvo[t])
        dm = fav.diebold_mariano(E, R, 4)
        rv = np.array(rev, float)
        lin.append([MEDIDAS[k], fav.metricas(E)["rmse"], fav.metricas(R)["rmse"], None if dm is None else dm["p"],
                    round(float(np.sqrt(np.mean(rv ** 2))), 3),
                    round(float(np.corrcoef(hora.loc[hora.index >= pd.Period(inicio, freq="Q"), k],
                                            final.loc[hora.index[hora.index >= pd.Period(inicio, freq="Q")], k])[0, 1]), 3),
                    len(E)])
    return {"tabela": lin, "na_hora": hora}

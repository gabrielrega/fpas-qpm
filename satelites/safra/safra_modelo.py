"""Modelo do satélite de safra: do LSPA ao valor adicionado da agropecuária.

O Levantamento Sistemático da Produção Agrícola (LSPA, IBGE, tabela 6588)
estima todo mês a produção do ano de cada lavoura. O satélite:

1. pondera a variação da produção de cada lavoura sobre o ano anterior pelo
   valor da produção do ano anterior (Produção Agrícola Municipal, PAM, tabela
   5457), como um índice de Laspeyres;
2. distribui cada lavoura pelos trimestres do ano com um calendário de
   colheita fixo (`CALENDARIO`), o que dá a variação da produção das lavouras
   em cada trimestre sobre o mesmo trimestre do ano anterior;
3. passa para o valor adicionado da agropecuária (índice de volume trimestral,
   tabela 1620) por uma ponte ``va = a + b·lavouras``, estimada desde 2008:
   ``b`` abaixo de 1 porque a pecuária e as lavouras fora do LSPA não andam
   com a safra.

O LSPA guarda a estimativa de cada mês, o que permite uma avaliação fora da
amostra com o que se sabia em cada mês.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas import dados as fdados

LAVOURAS = {
    "soja": (39443, "soja", [.70, .30, 0, 0]),
    "milho1": (39441, "milho", [.55, .45, 0, 0]),
    "milho2": (39442, "milho", [0, .30, .70, 0]),
    "cana": (39456, "cana", [.03, .30, .45, .22]),
    "cafe_arabica": (39454, "cafe", [0, .55, .45, 0]),
    "cafe_canephora": (39455, "cafe", [0, .60, .40, 0]),
    "algodao": (39429, "algodao", [0, .25, .70, .05]),
    "arroz": (39432, "arroz", [.55, .45, 0, 0]),
    "feijao1": (39436, "feijao", [.80, .20, 0, 0]),
    "feijao2": (39437, "feijao", [0, .70, .30, 0]),
    "feijao3": (39438, "feijao", [0, 0, .60, .40]),
    "trigo": (39445, "trigo", [0, 0, .35, .65]),
    "laranja": (39463, "laranja", [.15, .20, .35, .30]),
    "mandioca": (39467, "mandioca", [.25, .25, .25, .25]),
    "banana": (39449, "banana", [.25, .25, .25, .25]),
    "tomate": (39470, "tomate", [.25, .25, .25, .25]),
    "fumo": (39460, "fumo", [.60, .40, 0, 0]),
    "cacau": (39453, "cacau", [.20, .40, .10, .30]),
    "batata1": (39450, "batata", [.70, 0, 0, .30]),
    "batata2": (39451, "batata", [0, .50, .50, 0]),
    "batata3": (39452, "batata", [0, 0, .50, .50]),
    "sorgo": (39444, "sorgo", [0, .20, .60, .20]),
    "uva": (39471, "uva", [.60, 0, 0, .40]),
}
"""Lavoura: código no LSPA (classificação 48 da tabela 6588), grupo na PAM e
calendário de colheita (fração da produção do ano colhida em cada trimestre,
aproximação dos calendários da Conab e do IBGE)."""

PAM = {"soja": 40124, "milho": 40122, "cana": 40106, "cafe": 40139, "algodao": 40099, "arroz": 40102,
       "feijao": 40112, "trigo": 40127, "laranja": 40151, "mandioca": 40119, "banana": 40136, "tomate": 40126,
       "fumo": 40113, "cacau": 40138, "batata": 40105, "sorgo": 40125, "uva": 40274}
"""Grupo: código do produto na PAM (classificação 782 da tabela 5457)."""

ROTULOS = {"soja": "Soja", "milho1": "Milho, 1ª safra", "milho2": "Milho, 2ª safra", "cana": "Cana-de-açúcar",
           "cafe_arabica": "Café arábica", "cafe_canephora": "Café canéfora", "algodao": "Algodão", "arroz": "Arroz", "feijao1": "Feijão, 1ª safra",
           "feijao2": "Feijão, 2ª safra", "feijao3": "Feijão, 3ª safra", "trigo": "Trigo", "laranja": "Laranja",
           "mandioca": "Mandioca", "banana": "Banana", "tomate": "Tomate", "fumo": "Fumo", "cacau": "Cacau",
           "batata1": "Batata, 1ª safra", "batata2": "Batata, 2ª safra", "batata3": "Batata, 3ª safra",
           "sorgo": "Sorgo", "uva": "Uva"}
"""Nomes das lavouras."""

INICIO_PONTE = 2008
"""Primeiro ano da ponte (o LSPA na tabela 6588 começa em set/2006)."""

INICIO_OOS = 2010
"""Primeiro ano da avaliação fora da amostra."""

AGRO, PIB = 90687, 90707
"""Agropecuária e PIB na classificação 11255 das contas trimestrais."""


def coleta():
    """Baixa LSPA, PAM e contas trimestrais (SIDRA, com cópia local).

    Returns
    -------
    dict
        ``lspa`` (`lspa`), ``pam`` (`pam`), ``va`` (índice de volume da
        agropecuária, trimestral), ``nominal`` (agropecuária e PIB a preços
        correntes, R$ milhões, trimestral) e ``fontes``.
    """
    fontes = {}
    l, fontes["LSPA"] = fdados.tabela_sidra("lspa", 6588, 35, 48, [c for c, _, _ in LAVOURAS.values()])
    p, fontes["PAM"] = fdados.tabela_sidra("pam_valor", 5457, 215, 782, list(PAM.values()))
    v, fontes["Contas trimestrais (volume)"] = fdados.tabela_sidra("ct_volume", 1620, 583, 11255, [AGRO, PIB])
    n, fontes["Contas trimestrais (correntes)"] = fdados.tabela_sidra("ct_correntes", 1846, 585, 11255, [AGRO, PIB])
    return {"lspa": lspa(l), "pam": pam(p), "va": trimestral(v, AGRO), "nominal": pd.DataFrame(
        {"agro": trimestral(n, AGRO), "pib": trimestral(n, PIB)}), "fontes": fontes}


def lspa(t):
    """Painel do LSPA: estimativa de cada mês para a produção do ano.

    Parameters
    ----------
    t : pandas.DataFrame
        Tabela 6588 em formato longo (`fpas.dados.sidra`).

    Returns
    -------
    pandas.DataFrame
        Índice mensal (``PeriodIndex``, mês de referência da estimativa, que
        é sobre o ano desse mês), uma coluna por lavoura de `LAVOURAS`, toneladas.
    """
    cod = {c: k for k, (c, _, _) in LAVOURAS.items()}
    x = t.assign(lav=t["categoria"].astype(int).map(cod)).pivot_table(index="periodo", columns="lav", values="valor")
    x.index = pd.PeriodIndex([f"{str(p)[:4]}-{str(p)[4:6]}" for p in x.index], freq="M")
    return x.sort_index()


def pam(t):
    """Valor da produção da PAM por grupo e ano (R$ mil).

    Parameters
    ----------
    t : pandas.DataFrame
        Tabela 5457 (variável 215) em formato longo.

    Returns
    -------
    pandas.DataFrame
        Índice anual (``int``), uma coluna por grupo de `PAM`.
    """
    cod = {c: k for k, c in PAM.items()}
    x = t.assign(g=t["categoria"].astype(int).map(cod)).pivot_table(index="periodo", columns="g", values="valor")
    x.index = x.index.astype(int)
    return x.sort_index()


def trimestral(t, categoria):
    """Série trimestral de uma categoria das contas trimestrais.

    Parameters
    ----------
    t : pandas.DataFrame
        Tabela 1620 ou 1846 em formato longo.
    categoria : int
        Código na classificação 11255.

    Returns
    -------
    pandas.Series
        Índice trimestral (``PeriodIndex``).
    """
    x = t[t["categoria"].astype(int) == categoria]
    return pd.Series(x["valor"].values, index=pd.PeriodIndex(
        [f"{str(p)[:4]}Q{int(str(p)[4:])}" for p in x["periodo"]], freq="Q")).sort_index()


def final(L):
    """Produção de cada ano pela estimativa de dezembro do LSPA.

    Parameters
    ----------
    L : pandas.DataFrame
        Saída de `lspa`.

    Returns
    -------
    pandas.DataFrame
        Índice anual, uma coluna por lavoura, toneladas.
    """
    d = L[L.index.month == 12]
    d.index = d.index.year
    return d


def pesos(ano, P, Lfim):
    """Valor da produção do ano anterior por lavoura (R$ mil).

    Lavouras com mais de uma safra repartem o valor do grupo pela produção de
    cada safra no ano anterior.

    Parameters
    ----------
    ano : int
        Ano da estimativa.
    P : pandas.DataFrame
        Saída de `pam` (usa o ano anterior, ou o último disponível).
    Lfim : pandas.DataFrame
        Saída de `final`.

    Returns
    -------
    pandas.Series
        Peso de cada lavoura.
    """
    a = min(ano - 1, int(P.index.max()))
    q = Lfim.loc[ano - 1]
    w = {}
    for k, (_, g, _) in LAVOURAS.items():
        irm = [j for j, (_, gg, _) in LAVOURAS.items() if gg == g]
        tot = q[irm].sum()
        w[k] = P.loc[a, g] * (q[k] / tot if len(irm) > 1 and tot > 0 else 1.0)
    return pd.Series(w, dtype=float)


def lavouras_trimestre(ano, Q, Q0, w):
    """Variação da produção das lavouras em cada trimestre sobre o ano anterior.

    Parameters
    ----------
    ano : int
        Ano (só para a mensagem de erro).
    Q, Q0 : pandas.Series
        Produção estimada do ano e do ano anterior, por lavoura (toneladas).
    w : pandas.Series
        Saída de `pesos`.

    Returns
    -------
    numpy.ndarray
        Quatro variações, % sobre o mesmo trimestre do ano anterior.
    """
    out = []
    for t in range(4):
        s = pd.Series({k: cal[t] for k, (_, _, cal) in LAVOURAS.items()})
        ww = w * s
        r = Q.reindex(s.index) / Q0.reindex(s.index)
        ok = ww.notna() & r.notna() & np.isfinite(r) & (ww > 0)
        if not ok.any():
            raise ValueError(f"sem lavouras com dado em {ano}")
        out.append(100 * float((ww[ok] * r[ok]).sum() / ww[ok].sum() - 1))
    return np.array(out)


def historico(L, P, va):
    """Lavouras (estimativa final) e valor adicionado da agropecuária, por trimestre.

    Parameters
    ----------
    L, P : pandas.DataFrame
        Saídas de `lspa` e `pam`.
    va : pandas.Series
        Índice de volume da agropecuária (tabela 1620).

    Returns
    -------
    pandas.DataFrame
        Índice trimestral desde `INICIO_PONTE`; ``lavouras`` e ``va`` (% sobre
        o mesmo trimestre do ano anterior).
    """
    Lf = final(L)
    yoy = (va / va.shift(4) - 1) * 100
    lin = []
    for ano in range(INICIO_PONTE, int(Lf.index.max()) + 1):
        if ano - 1 not in Lf.index:
            continue
        c = lavouras_trimestre(ano, Lf.loc[ano], Lf.loc[ano - 1], pesos(ano, P, Lf))
        for t in range(4):
            q = pd.Period(f"{ano}Q{t + 1}", freq="Q")
            lin.append({"q": q, "lavouras": c[t], "va": yoy.get(q, np.nan)})
    return pd.DataFrame(lin).set_index("q")


def ponte(H, ate=None):
    """Ponte ``va = a + b·lavouras`` por MQO.

    Parameters
    ----------
    H : pandas.DataFrame
        Saída de `historico`.
    ate : int, optional
        Último ano usado.

    Returns
    -------
    dict
        ``a``, ``b``, ``r2``, ``dp`` (desvio do resíduo, p.p.) e ``n``.
    """
    d = H.dropna()
    if ate is not None:
        d = d[d.index.year <= ate]
    X = np.column_stack([np.ones(len(d)), d["lavouras"]])
    (a, b), *_ = np.linalg.lstsq(X, d["va"].to_numpy(), rcond=None)
    e = d["va"].to_numpy() - X @ [a, b]
    return {"a": float(a), "b": float(b), "r2": float(1 - e.var() / d["va"].var()), "dp": float(e.std()), "n": len(d)}


def avaliar(L, P, va, H):
    """Avaliação fora da amostra por mês de informação do LSPA.

    Para cada ano desde `INICIO_OOS` e cada mês de referência do LSPA, prevê
    a variação do valor adicionado da agropecuária nos quatro trimestres do
    ano com a estimativa daquele mês e a ponte estimada até o ano anterior.
    Referência: a média histórica da variação (até o ano anterior).

    Parameters
    ----------
    L, P : pandas.DataFrame
        Saídas de `lspa` e `pam`.
    va : pandas.Series
        Índice de volume da agropecuária.
    H : pandas.DataFrame
        Saída de `historico`.

    Returns
    -------
    dict
        ``tabela``: linhas (mês, RMSE do satélite, RMSE da média, p de
        Diebold-Mariano, n) em p.p.; ``anual``: o mesmo para a média do ano;
        ``anos`` (primeiro e último).
    """
    from fpas import avaliacao as fav

    Lf = final(L)
    yoy = (va / va.shift(4) - 1) * 100
    E = {m: ([], []) for m in range(1, 13)}
    A = {m: ([], []) for m in range(1, 13)}
    anos = [a for a in range(INICIO_OOS, int(L.index.max().year) + 1) if a - 1 in Lf.index]
    for ano in anos:
        p = ponte(H, ano - 1)
        mu = float(H["va"].dropna()[H["va"].dropna().index.year < ano].mean())
        w = pesos(ano, P, Lf)
        for m in range(1, 13):
            per = pd.Period(f"{ano}-{m:02d}", freq="M")
            if per not in L.index:
                continue
            c = p["a"] + p["b"] * lavouras_trimestre(ano, L.loc[per], Lf.loc[ano - 1], w)
            real = [yoy.get(pd.Period(f"{ano}Q{t + 1}", freq="Q"), np.nan) for t in range(4)]
            for t in range(4):
                if np.isfinite(real[t]):
                    E[m][0].append(c[t] - real[t])
                    E[m][1].append(mu - real[t])
            if all(np.isfinite(real)):
                A[m][0].append(c.mean() - np.mean(real))
                A[m][1].append(mu - np.mean(real))
    rm = lambda x: fav.metricas(x)["rmse"]

    def linhas(D):
        out = []
        for m in range(1, 13):
            s, r = D[m]
            if len(s) < 3:
                continue
            dm = fav.diebold_mariano(s, r)
            out.append([m, rm(s), rm(r), None if dm is None else dm["p"], len(s)])
        return out
    return {"tabela": linhas(E), "anual": linhas(A), "anos": [anos[0], anos[-1]]}


def projetar(L, P, H, nominal, va, ano=None):
    """Agropecuária do ano corrente pela última estimativa do LSPA.

    Parameters
    ----------
    L, P : pandas.DataFrame
        Saídas de `lspa` e `pam`.
    H : pandas.DataFrame
        Saída de `historico`.
    nominal : pandas.DataFrame
        ``agro`` e ``pib`` a preços correntes, trimestral.
    va : pandas.Series
        Índice de volume da agropecuária (para os trimestres já divulgados e
        os pesos da média anual).
    ano : int, optional
        Ano; padrão, o da última estimativa.

    Returns
    -------
    dict
        ``ano``, ``mes`` (última estimativa), ``ponte`` (`ponte`),
        ``lavouras`` e ``modelo`` (% sobre o mesmo trimestre do ano anterior,
        4 valores), ``va`` (o realizado nos trimestres já divulgados, o
        ``modelo`` nos demais), ``divulgado`` (4 booleanos), ``contribuicao``
        (p.p. do PIB no trimestre: peso nominal da agropecuária no mesmo
        trimestre do ano anterior vezes ``va``), ``anual`` (crescimento da
        agropecuária no ano, com os níveis do ano anterior como pesos) e
        ``culturas`` (produção do ano anterior e estimada, variação e peso,
        por lavoura).
    """
    per = L.dropna(how="all").index.max()
    ano = ano or per.year
    Lf = final(L)
    p = ponte(H, ano - 1)
    w = pesos(ano, P, Lf)
    Q, Q0 = L.loc[per], Lf.loc[ano - 1]
    c = lavouras_trimestre(ano, Q, Q0, w)
    mod = p["a"] + p["b"] * c
    yoy = (va / va.shift(4) - 1) * 100
    qs = [pd.Period(f"{ano}Q{t + 1}", freq="Q") for t in range(4)]
    div = [bool(np.isfinite(yoy.get(q, np.nan))) for q in qs]
    v = np.array([float(yoy[q]) if d else float(m) for q, d, m in zip(qs, div, mod)])
    n0 = np.array([float(va.get(q - 4, np.nan)) for q in qs])
    anual = float(100 * ((n0 * (1 + v / 100)).sum() / n0.sum() - 1)) if np.all(np.isfinite(n0)) else float(np.mean(v))
    sh = [float(nominal["agro"].get(pd.Period(f"{ano - 1}Q{t + 1}", freq="Q"), np.nan) /
                nominal["pib"].get(pd.Period(f"{ano - 1}Q{t + 1}", freq="Q"), np.nan)) for t in range(4)]
    cult = [{"lavoura": k, "anterior": float(Q0[k]), "estimada": float(Q[k]), "variacao": float(100 * (Q[k] / Q0[k] - 1)),
             "peso": float(100 * w[k] / w.sum())} for k in LAVOURAS if np.isfinite(Q.get(k, np.nan)) and Q0.get(k, 0) > 0]
    return {"ano": ano, "mes": str(per), "ponte": p, "lavouras": c.tolist(), "modelo": mod.tolist(), "va": v.tolist(),
            "divulgado": div, "contribuicao": [s_ * x for s_, x in zip(sh, v)], "peso_nominal": sh,
            "anual": anual, "culturas": sorted(cult, key=lambda x: -x["peso"])}

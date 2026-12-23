"""Bloco a jusante de contas fiscais: juros nominais e resultado nominal a
partir do primário, da dívida bruta e da Selic da projeção (ADR 0036).

O primário (``PRIM_T``) e a dívida bruta (``DIV``) já saem do modelo central
desde a 1.10.0; o bloco acrescenta os juros nominais em 12 meses, pela taxa
implícita histórica em relação à Selic, e o resultado nominal. Não volta para
a projeção.

Desde a 1.30.0, projeta também a arrecadação das receitas federais (Receita
Federal) pela elasticidade ao PIB nominal (ADR 0071): o acumulado do ano já
divulgado mais o resto do ano anterior corrigido pela elasticidade. Desde a
1.31.0, também a receita líquida do governo central (ADR 0073). O primário do
modelo não muda com elas.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import dados as fdados

PREMISSAS = Path(__file__).resolve().parent.parent / "satelites" / "fiscal" / "premissas.toml"
"""Metas da LDO (as mesmas do satélite fiscal), mostradas ao lado da projeção."""

JANELA = 8
"""Trimestres usados para estimar a razão entre os juros e a conta dívida × Selic."""


URL_RFB = "https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/relatorios/arrecadacao-federal/{ano}/analise-mensal-{mes}-{ano}-anexo.xlsx"
"""Anexo em Excel da análise mensal da arrecadação (Receita Federal)."""

MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
"""Abreviação dos meses no nome do anexo."""

URL_RTN = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=resultado-do-tesouro-nacional"
"""Conjunto do Resultado do Tesouro Nacional: a planilha muda de nome a cada mês."""

INICIO_RECEITA = 2001
"""Primeiro ano da elasticidade."""


def _tabela_rfb(planilha):
    v = planilha.reset_index(drop=True)
    rot = v[0].astype(str).str.strip()
    cab = v.index[v[1].astype(str).str.startswith("1995")][0]
    lin = v[rot.str.startswith("TOTAL GERAL")].iloc[0]
    return {int(str(a)[:4]): float(x) for a, x in zip(v.loc[cab, 1:], lin[1:]) if str(a)[:4].isdigit()}


def _baixar_receita(tabela, hoje=None):
    import io
    m = pd.Period(hoje or pd.Timestamp.today(), freq="M")
    erro = None
    for k in range(1, 5):       # o anexo sai cerca de um mês depois
        p = m - k
        try:
            b = fdados.baixar(URL_RFB.format(ano=p.year, mes=MESES[p.month - 1]), tentativas=2, timeout=60, navegador=True)
        except Exception as e:  # noqa: BLE001
            erro = e
            if getattr(e.__cause__, "code", None) == 404:       # mês ainda não publicado: tenta o anterior
                continue
            break
        x = _tabela_rfb(pd.read_excel(io.BytesIO(b), sheet_name=tabela, header=None, engine="calamine"))
        if tabela == "Tabela IV":       # ano calendário: o corrente só entra completo
            return pd.Series({pd.Timestamp(a, 12, 1): v / 1e3 for a, v in x.items() if a < p.year or p.month == 12})
        return pd.Series({pd.Timestamp(a, p.month, 1): v / 1e3 for a, v in x.items()})
    raise erro


def receita():
    """Arrecadação das receitas federais, com cópia local.

    Returns
    -------
    anual : pandas.Series
        Total por ano completo, desde 1995, R$ bilhões correntes (índice em dezembro).
    acumulado : pandas.Series
        Do começo do ano até o último mês divulgado, em cada ano, R$ bilhões
        (índice nesse mês).
    fonte : str
        Fonte efetiva.
    """
    a, f = fdados.com_copia("rfb_receita_anual", lambda: _baixar_receita("Tabela IV"), "Receita Federal, análise mensal da arrecadação")
    c, _ = fdados.com_copia("rfb_receita_acumulada", lambda: _baixar_receita("Tabela V"), "Receita Federal, análise mensal da arrecadação")
    return a, c, f


def _baixar_rtn():
    import io
    import json
    p = json.loads(fdados.baixar(URL_RTN, tentativas=2, timeout=60, navegador=True))["result"]["resources"]
    url = next(x["url"] for x in p if "rie Hist" in x["name"] and x["url"].lower().endswith(".xlsx"))
    v = pd.read_excel(io.BytesIO(fdados.baixar(url, tentativas=2, timeout=120, navegador=True)), sheet_name="1.1", header=None, engine="calamine")
    return _tabela_rtn(v)


def _tabela_rtn(v):
    rot = v[0].astype(str).str.strip()
    cab = v.index[rot == "Discriminação"][0]
    lin = v[rot.str.startswith("3. RECEITA LÍQUIDA")].iloc[0]
    return pd.Series(lin[1:].to_numpy(float) / 1e3, index=pd.to_datetime(v.loc[cab, 1:].to_numpy())).dropna()


def receita_liquida():
    """Receita líquida do governo central (Resultado do Tesouro Nacional), com cópia local.

    Returns
    -------
    anual, acumulado : pandas.Series
        Como em `receita`.
    fonte : str
        Fonte efetiva.
    """
    s, f = fdados.com_copia("rtn_receita_liquida", _baixar_rtn, "Tesouro Nacional, Resultado do Tesouro Nacional, tabela 1.1")
    return (*por_ano(s), f)


def por_ano(s):
    """Total dos anos completos e acumulado até o último mês, em cada ano.

    Parameters
    ----------
    s : pandas.Series
        Fluxo mensal, com índice de datas.

    Returns
    -------
    anual, acumulado : pandas.Series
        Na unidade de `s`.
    """
    i = pd.DatetimeIndex(s.index)
    m = i[-1].month
    g = s.groupby(i.year)
    a = g.sum()[g.count() == 12]
    c = s[i.month <= m].groupby(i.year[i.month <= m]).sum()
    return a.set_axis(pd.to_datetime([f"{x}-12-01" for x in a.index])), c.set_axis(pd.to_datetime([f"{x}-{m:02d}-01" for x in c.index]))


def insumos_receita(anual, acumulado, pib_nominal, fonte=""):
    """Elasticidade da arrecadação ao PIB nominal e o ano em curso.

    Regressão sem constante da variação anual da arrecadação na do PIB nominal
    (100·Δlog), desde `INICIO_RECEITA`.

    Parameters
    ----------
    anual, acumulado : pandas.Series
        Saída de `receita`.
    pib_nominal : pandas.Series
        PIB nominal anual, R$ bilhões, indexado por data.
    fonte : str
        Fonte da arrecadação.

    Returns
    -------
    dict
        ``elasticidade`` e ``ep`` (erro-padrão), ``dp`` (desvio do resíduo,
        p.p.), ``amostra``, ``anual`` (últimos 4 anos, R$ bilhões), ``mes``,
        ``ano``, ``acumulado`` e ``acumulado_ant`` (até `mes`, no ano em curso
        e no anterior) e ``fonte``.
    """
    a = pd.Series(anual.to_numpy(float), index=pd.DatetimeIndex(anual.index).year)
    y = pd.Series(pib_nominal.to_numpy(float), index=pd.DatetimeIndex(pib_nominal.index).year)
    d = pd.DataFrame({"r": 100 * np.log(a).diff(), "y": 100 * np.log(y).diff()}).dropna().loc[INICIO_RECEITA:]
    b = float((d["r"] * d["y"]).sum() / (d["y"] ** 2).sum())
    dp = float(np.sqrt(((d["r"] - b * d["y"]) ** 2).sum() / (len(d) - 1)))
    c = acumulado.copy()
    c.index = pd.DatetimeIndex(c.index)
    u = c.index[-1]
    return {"elasticidade": round(b, 3), "ep": round(dp / float(np.sqrt((d["y"] ** 2).sum())), 3), "dp": round(dp, 2),
            "amostra": [int(d.index[0]), int(d.index[-1])], "anual": {str(k): round(float(v), 1) for k, v in a.iloc[-4:].items()},
            "ano": u.year, "mes": u.month, "acumulado": round(float(c.iloc[-1]), 1), "acumulado_ant": round(float(c.iloc[-2]), 1), "fonte": fonte}


def projetar_receita(ins, pib_nominal, nome="receita"):
    """Arrecadação anual com o PIB nominal da projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos_receita`.
    pib_nominal : list of dict
        Saída do bloco `blocos.pib_nominal`: ``ano``, ``pib_nominal`` (R$
        bilhões) e ``nominal`` (crescimento, %).
    nome : str, default "receita"
        Prefixo dos campos.

    Returns
    -------
    dict
        Ano → ``receita_rs`` (R$ bilhões), ``receita_var`` (%) e
        ``receita_pib`` (% do PIB).
    """
    obs = {int(a): v for a, v in ins["anual"].items()}
    out, ant = {}, None
    for l in pib_nominal:
        a = l["ano"]
        ant = ant if ant is not None else obs.get(a - 1)
        if ant is None or l.get("nominal") is None:
            continue
        fator = (1 + l["nominal"] / 100) ** ins["elasticidade"]
        if a in obs:
            v = obs[a]
        elif a == ins["ano"]:
            v = ins["acumulado"] + (ant - ins["acumulado_ant"]) * fator
        else:
            v = ant * fator
        out[a] = {f"{nome}_rs": round(v, 1), f"{nome}_var": round(100 * (v / ant - 1), 2), f"{nome}_pib": round(100 * v / l["pib_nominal"], 2)}
        ant = v
    return out


def _fim_tri(s):
    s = s.copy()
    s.index = pd.DatetimeIndex(s.index).to_period("M")
    q = s.groupby(s.index.asfreq("Q")).agg(["last", "count"])
    return q["last"].where(q["count"] == 3).dropna()


def _media_tri(s):
    s = s.copy()
    s.index = pd.DatetimeIndex(s.index).to_period("M")
    q = s.groupby(s.index.asfreq("Q")).agg(["mean", "count"])
    return q["mean"].where(q["count"] == 3).dropna()


def montar_insumos(nfsp_nom, nfsp_prim, dbgg, selic, metas=None, fontes=None):
    """Insumos a partir das séries mensais.

    Parameters
    ----------
    nfsp_nom, nfsp_prim : pandas.Series
        NFSP nominal e primária do setor público consolidado em 12 meses, % do
        PIB, mensais (+ = déficit; SGS 5727 e 5793).
    dbgg : pandas.Series
        Dívida bruta do governo geral, % do PIB, mensal (SGS 13762).
    selic : pandas.Series
        Selic efetiva, média do mês, % a.a. (SGS 4189).
    metas : dict, optional
        Meta do governo central por ano, % do PIB.
    fontes : dict, optional
        Fonte efetiva de cada série.

    Returns
    -------
    dict
        ``k`` (juros em 12 meses ÷ (dívida média dos 4 trimestres anteriores ×
        Selic média dos últimos 4 trimestres ÷ 100), média dos últimos
        `JANELA` trimestres), ``janela``, ``juros`` (histórico recente dos
        juros nominais em 12 meses, % do PIB, por trimestre), ``ultimo``,
        ``meta_gc`` e ``fontes``.
    """
    juros = _fim_tri(nfsp_nom) - _fim_tri(nfsp_prim)
    d = _fim_tri(dbgg)
    i = _media_tri(selic)
    x = pd.DataFrame({"juros": juros, "dmed": d.shift(1).rolling(4).mean(), "imed": i.rolling(4).mean()}).dropna()
    r = (x["juros"] / (x["dmed"] * x["imed"] / 100)).iloc[-JANELA:]
    return {"k": round(float(r.mean()), 4), "janela": [str(r.index[0]), str(r.index[-1])],
            "juros": {str(q): round(float(v), 3) for q, v in juros.dropna().iloc[-8:].items()},
            "ultimo": str(juros.dropna().index[-1]), "meta_gc": {str(a): v for a, v in (metas or {}).items()},
            "fontes": fontes or {}}


def insumos():
    """Baixa as séries do SGS e monta os insumos (`montar_insumos`).

    Returns
    -------
    dict
        Insumos do bloco.
    """
    s, f = {}, {}
    for nome, cod in {"nfsp_nom": 5727, "nfsp_prim": 5793, "dbgg": 13762, "selic": 4189}.items():
        s[nome], f[nome] = fdados.serie_sgs(cod)
    metas = None
    if PREMISSAS.exists():
        metas = {int(a): float(v) for a, v in tomllib.loads(PREMISSAS.read_text())["ldo"]["meta_gc"].items()}
    ins = montar_insumos(s["nfsp_nom"], s["nfsp_prim"], s["dbgg"], s["selic"], metas, f)
    for nome, fonte in (("receita", receita), ("liquida", receita_liquida)):
        try:
            a, c, fr = fonte()
            pn, _ = fdados.serie_sgs(1207)      # PIB nominal anual, R$
            ins[nome] = insumos_receita(a, c, pn / 1e9, fr)
        except Exception as e:  # noqa: BLE001 — sem a receita, o resto do bloco continua
            print(f"contas fiscais: {nome} indisponível ({e})")
    return ins


def projetar(ins, trimestres_hist, trimestres_proj, hist, proj, pib_nominal=None):
    """Contas fiscais sobre uma projeção.

    Parameters
    ----------
    ins : dict
        Saída de `insumos`.
    trimestres_hist, trimestres_proj : list of str
        Trimestres do histórico e da projeção.
    hist, proj : dict of list
        Séries exibidas (usa ``PRIM_T``, primário em 12 meses, % do PIB;
        ``DIV``, dívida bruta, % do PIB; ``RS``, Selic, % a.a.).
    pib_nominal : list of dict, optional
        Saída do bloco `blocos.pib_nominal` (``ano``, ``pib_nominal`` em R$
        bilhões), para o primário em reais.

    Returns
    -------
    dict
        ``trimestral`` (``trimestres``, ``primario``, ``juros``, ``nominal`` e
        ``divida``, % do PIB; resultado nominal com + = superávit) e ``anual``
        (4º trimestre de cada ano: as mesmas contas, ``meta_gc``,
        ``primario_rs``, R$ bilhões, e a arrecadação federal e a receita líquida do
        governo central, de `projetar_receita`), ou ``{}`` sem ``PRIM_T``/``DIV``.
    """
    if "PRIM_T" not in proj or "DIV" not in proj:
        return {}
    comb = lambda v: np.array([np.nan if x is None else x for x in hist[v] + proj[v]], float)  # noqa: E731
    p, d, i = comb("PRIM_T"), comb("DIV"), comb("RS")
    n0 = len(trimestres_hist)
    juros = []
    for t in range(n0, n0 + len(trimestres_proj)):
        juros.append(ins["k"] * np.nanmean(d[t - 4:t]) * np.nanmean(i[t - 3:t + 1]) / 100)
    juros = np.array(juros)
    pp, dp = p[n0:], d[n0:]
    nominal = pp - juros
    r = lambda a: [round(float(x), 3) for x in a]  # noqa: E731
    pn = {l["ano"]: l.get("pib_nominal") for l in (pib_nominal or [])}
    rec = {}
    for nome in ("receita", "liquida"):
        for a, x in (projetar_receita(ins[nome], pib_nominal or [], nome) if ins.get(nome) else {}).items():
            rec.setdefault(a, {}).update(x)
    anual = []
    for k, q in enumerate(trimestres_proj):
        if q.endswith("Q4"):
            a = int(q[:4])
            linha = {"ano": a, "primario": round(float(pp[k]), 3), "juros": round(float(juros[k]), 3),
                     "nominal": round(float(nominal[k]), 3), "divida": round(float(dp[k]), 2),
                     "meta_gc": ins.get("meta_gc", {}).get(str(a))}
            if pn.get(a):
                linha["primario_rs"] = round(float(pp[k]) / 100 * pn[a], 1)
            linha.update(rec.get(a, {}))
            anual.append(linha)
    return {"trimestral": {"trimestres": list(trimestres_proj), "primario": r(pp), "juros": r(juros), "nominal": r(nominal), "divida": r(dp)},
            "anual": anual}

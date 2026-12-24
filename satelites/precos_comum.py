"""Base comum dos satélites de inflação por grupo: alimentos, administrados e serviços.

Cada satélite projeta um grupo do IPCA, trimestral e dessazonalizado, e se
compara com um AR(1) e com o mesmo grupo no satélite de IPCA
(`satelites.ipca.ipca_modelo`). A sugestão ao QPM troca só esse grupo na
projeção do satélite de IPCA, então nenhum dos três lê o outro (ADR 0067).

Taxas em % a.a. (tri anualizado, dessazonalizado), salvo indicação.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as D
from fpas import satelite as fs

GRUPOS = {"alim": 27864, "ind": 27863, "serv": 10844, "adm": 4449}
"""Grupos do IPCA no SGS, variação mensal, %."""

ROTULOS = {"alim": "Alimentação no domicílio", "ind": "Bens industriais", "serv": "Serviços", "adm": "Administrados"}
"""Nomes dos grupos."""

BLOCO = {"alim": ("DLA_CPIN", ("alim", "adm")), "adm": ("DLA_CPIN", ("alim", "adm")), "serv": ("DLA_CPIX", ("ind", "serv"))}
"""Grupo: variável do QPM a que ele pertence e os dois grupos dela."""

COVID = ("2020Q1", "2021Q4")
"""Trimestres fora da estimação e dos alvos da avaliação."""

INICIO_OOS = "2011Q4"
"""Primeira origem da avaliação."""

H = 4
"""Trimestres projetados."""

HORIZONTES = (1, 2, 4)
"""Horizontes avaliados."""

EDICAO_IPCA = Path(__file__).resolve().parent / "ipca" / "saida" / "ultima.json"
"""Última edição do satélite de IPCA."""


def covid(q):
    """Diz se um trimestre está em 2020–21.

    Parameters
    ----------
    q : pandas.Period
        Trimestre.

    Returns
    -------
    bool
    """
    return pd.Period(COVID[0], freq="Q") <= q <= pd.Period(COVID[1], freq="Q")


def focus12():
    """Expectativa de IPCA para 12 meses do Focus, média do mês, com cópia local.

    Returns
    -------
    serie : pandas.Series
        Mediana suavizada, %, mensal.
    fonte : str
        Fonte efetiva.
    """
    def baixar():
        f = D.olinda("ExpectativasMercadoInflacao12Meses", "Indicador eq 'IPCA' and Suavizada eq 'S' and baseCalculo eq 0", "Data,Mediana")
        return f.assign(Data=pd.to_datetime(f["Data"])).set_index("Data")["Mediana"].sort_index().resample("MS").mean()
    return D.com_copia("focus_ipca12m", baixar, "BCB Focus (Olinda), IPCA 12 meses")


def media_trimestral(s):
    """Média dos trimestres completos de uma série mensal.

    Parameters
    ----------
    s : pandas.Series
        Mensal, índice de datas.

    Returns
    -------
    pandas.Series
        Trimestral (índice ``Period``), na unidade de `s`.
    """
    g = s.dropna().groupby(s.dropna().index.to_period("Q"))
    return g.mean()[g.count() == 3]


def anualizar(m):
    """Variação de três meses anualizada.

    Parameters
    ----------
    m : array_like
        Três variações mensais, %.

    Returns
    -------
    float
        % a.a.
    """
    return float((np.prod(1 + np.asarray(m, float) / 100) ** 4 - 1) * 100)


def carrego(s, o, h=H):
    """Variação trimestral de uma cotação parada no último mês observado.

    A média do trimestre seguinte já muda porque o último mês difere da média
    do trimestre: é a parte da variação conhecida na origem.

    Parameters
    ----------
    s : pandas.Series
        Cotação mensal, em nível.
    o : pandas.Period
        Origem (trimestre completo).
    h : int
        Trimestres.

    Returns
    -------
    list of float
        400 × variação do log, % a.a.; zero depois do primeiro.
    """
    s = s.dropna()
    q = s.index.to_period("Q")
    return [400 * float(np.log(s[q <= o].iloc[-1] / s[q == o].mean()))] + [0.0] * (h - 1)


def prever_adl(q, y, xs, o, futuros=None, h=H):
    r"""Projeção de uma equação com defasagens distribuídas, estimada até a origem.

    MQO de :math:`y_t = c + \rho\,y_{t-1} + \sum_j\sum_{l\in L_j}\beta_{jl}\,x_{j,t-l}`,
    sem 2020–21.

    Parameters
    ----------
    q : pandas.DataFrame
        Base trimestral.
    y : str
        Série explicada.
    xs : dict
        Explicativas e defasagens (0 = mesmo trimestre).
    o : pandas.Period
        Origem.
    futuros : dict, optional
        Valores das explicativas depois da origem; sem eles, o último valor.
    h : int
        Horizonte.

    Returns
    -------
    previsao : numpy.ndarray
        `h` trimestres.
    coef : dict
        Coeficientes, por nome.
    """
    hist = q.loc[:o]
    d = pd.concat([hist, pd.DataFrame(np.nan, index=pd.period_range(o + 1, o + h, freq="Q"), columns=hist.columns)])
    for x in xs:
        d.loc[o + 1:, x] = (futuros or {}).get(x, float(hist[x].dropna().iloc[-1]))
    v = {c: np.array(d[c], dtype=float) for c in {y, *xs}}
    nomes = ["constante", f"{y}(-1)"] + [f"{x}({-k})" if k else x for x in xs for k in xs[x]]
    lin = lambda i: [1.0, v[y][i - 1]] + [v[x][i - k] for x in xs for k in xs[x]]  # noqa: E731
    ini = max([1] + [k for x in xs for k in xs[x]])
    pos = [i for i in range(ini, len(hist)) if not covid(d.index[i])]
    X, Y = np.array([lin(i) for i in pos]), v[y][pos]
    ok = np.isfinite(X).all(axis=1) & np.isfinite(Y)
    if ok.sum() < 20:
        return np.full(h, np.nan), {}
    b = np.linalg.lstsq(X[ok], Y[ok], rcond=None)[0]
    for i in range(len(hist), len(d)):
        v[y][i] = float(np.dot(b, lin(i)))
    return v[y][len(hist):].copy(), dict(zip(nomes, map(float, b)))


def base_ipca():
    """Base mensal do satélite de IPCA, para refazer a projeção dele no passado.

    Returns
    -------
    pandas.DataFrame
        Saída de `satelites.ipca.ipca_modelo.tratamento`.
    """
    from satelites.ipca import ipca_modelo as im
    return im.tratamento(im.coleta("")["df"])


def grupo_no_satelite_ipca(df, grupo, origens, h=H):
    """Projeção de um grupo pelo satélite de IPCA em cada origem.

    Parameters
    ----------
    df : pandas.DataFrame
        Saída de `base_ipca`.
    grupo : str
        Grupo de `GRUPOS`.
    origens : iterable of pandas.Period
        Trimestres de origem.
    h : int
        Horizonte.

    Returns
    -------
    dict
        Origem → numpy.ndarray com `h` trimestres, % a.a.
    """
    from qpm.dados import fatores_sazonais
    from satelites.ipca import ipca_modelo as im
    out = {}
    for o in origens:
        t = o.asfreq("M", "end").to_timestamp()
        if t not in df.index:
            continue
        p, *_ = im.projeta(df, t, 3 * h, eventos_futuros=False)
        f = fatores_sazonais(df[grupo].loc[:t].dropna())
        x = (p[grupo] - p.index.month.map(f).values).to_numpy()
        out[o] = np.array([anualizar(x[3 * k:3 * k + 3]) for k in range(h)])
    return out


def avaliar(real, prever, ref=None, inicio=INICIO_OOS):
    """Erro fora da amostra contra o AR(1) e contra o satélite de IPCA.

    Parameters
    ----------
    real : pandas.Series
        Grupo observado, trimestral.
    prever : callable
        Recebe a origem e devolve `H` trimestres.
    ref : dict, optional
        Saída de `grupo_no_satelite_ipca`.
    inicio : str
        Primeira origem.

    Returns
    -------
    dict
        Horizonte → ``modelo``, ``ar1``, ``ipca`` (RMSE, p.p. a.a.), ``p_ar1``,
        ``p_ipca`` (Diebold-Mariano) e ``n``, sem alvos em 2020–21.
    """
    E = {h: {"modelo": [], "ar1": [], "ipca": []} for h in HORIZONTES}
    for o in real.index[(real.index >= pd.Period(inicio, freq="Q")) & (real.index < real.index[-1])]:
        p = prever(o)
        if not np.isfinite(p[0]):
            continue
        hs = real.loc[:o].dropna()
        par = [(a, b) for q0, a, b in zip(hs.index[1:], hs.values[:-1], hs.values[1:]) if not covid(q0)]
        rho, c = np.polyfit(*np.array(par).T, 1)
        ar = [float(real[o])]
        for _ in range(H):
            ar.append(c + rho * ar[-1])
        for h in HORIZONTES:
            if o + h in real.index and not covid(o + h):
                y = float(real[o + h])
                E[h]["modelo"].append(p[h - 1] - y)
                E[h]["ar1"].append(ar[h] - y)
                E[h]["ipca"].append(ref[o][h - 1] - y if ref and o in ref else np.nan)
    pv = lambda a, b, h: (fav.diebold_mariano(a, b, h) or {}).get("p")  # noqa: E731
    return {h: {**{k: fav.metricas(e[k])["rmse"] for k in e}, "p_ar1": pv(e["modelo"], e["ar1"], h),
                "p_ipca": pv(e["modelo"], e["ipca"], h), "n": len(e["modelo"])} for h, e in E.items()}


def passa(av):
    """Critério comum: erra menos que o AR(1) e que o satélite de IPCA em 1 e 2 trimestres.

    Parameters
    ----------
    av : dict
        Saída de `avaliar`.

    Returns
    -------
    bool
    """
    return all(av[h]["modelo"] < min(x for x in (av[h]["ar1"], av[h]["ipca"]) if x is not None) for h in (1, 2))


def resumo_avaliacao(ficha, av, nota=""):
    """Avaliação no formato comum das edições.

    Parameters
    ----------
    ficha : dict
        Ficha do satélite.
    av : dict
        Saída de `avaliar`.
    nota : str
        Complemento da nota.

    Returns
    -------
    dict
        Saída de `fpas.avaliacao.resumo`.
    """
    return fav.resumo(ficha["criterio"], "passa" if passa(av) else "nao_passa",
                      [[str(h), a["modelo"], a["ar1"], a["ipca"], a["p_ar1"], a["p_ipca"], str(a["n"])] for h, a in av.items()],
                      ["Trimestres à frente", "RMSE modelo", "RMSE AR(1)", "RMSE satélite de IPCA", "p contra o AR(1)",
                       "p contra o de IPCA", "Origens"], "p.p. a.a.",
                      ("Tri anualizado e dessazonalizado; origens no fim de cada trimestre, sem alvos em 2020–21, com os dados "
                       "finais. " + nota).strip())


def meses_em_curso(mensal, ultimo, prev):
    """Troca, no trimestre em curso, os meses projetados pelos já divulgados.

    Parameters
    ----------
    mensal : pandas.Series
        Variação mensal do grupo, %, sem ajuste.
    ultimo : pandas.Period
        Último trimestre completo.
    prev : array_like
        Projeção a partir de `ultimo`, % a.a.

    Returns
    -------
    previsao : numpy.ndarray
        Com o primeiro trimestre refeito: meses divulgados dessazonalizados e,
        no resto, o ritmo da projeção.
    meses : int
        Meses divulgados do trimestre em curso.
    """
    from qpm.dados import dessazonalizar
    sa = dessazonalizar(mensal.dropna())
    obs = sa[sa.index.to_period("Q") == ultimo + 1].tolist()
    out = np.array(prev, float)
    if obs:
        ritmo = ((1 + out[0] / 100) ** (1 / 12) - 1) * 100
        out[0] = anualizar(obs + [ritmo] * (3 - len(obs)))
    return out, len(obs)


def edicao_ipca(mensais, arq=EDICAO_IPCA, h=H + 1):
    """Grupos do IPCA na última edição do satélite de IPCA, por trimestre.

    Parameters
    ----------
    mensais : dict of pandas.Series
        Variação mensal observada dos grupos (`GRUPOS`), %.
    arq : pathlib.Path
        Edição do satélite de IPCA.
    h : int
        Máximo de trimestres.

    Returns
    -------
    dict or None
        ``edicao``, ``grupos`` (DataFrame trimestral, % a.a.) e ``bloco``
        (``DLA_CPIN`` e ``DLA_CPIX`` nos trimestres que a edição traz, % a.a.);
        ``None`` sem edição.
    """
    from qpm.dados import fatores_sazonais
    if not Path(arq).exists():
        return None
    e = json.loads(Path(arq).read_text())
    g = {}
    for k, s in mensais.items():
        s = s.dropna()
        p = pd.Series({pd.Timestamp(f"{m}-01"): v[k] for m, v in e["dados"]["mensal"].items()}, dtype=float)
        t = pd.concat([s, p[p.index > s.index[-1]]]).sort_index()
        t = t - t.index.month.map(fatores_sazonais(s)).values
        gr = t.groupby(t.index.to_period("Q"))
        g[k] = gr.apply(anualizar)[gr.count() == 3]
    return {"edicao": e["edicao"], "grupos": pd.DataFrame(g).dropna(),
            "bloco": {v: {l["trimestre"]: l[v] for l in e["dados"]["trimestres"]} for v in ("DLA_CPIN", "DLA_CPIX")}}


def trocar_grupo(grupo, trimestres, prev, ed):
    """Bloco do QPM com um grupo do satélite de IPCA trocado pela projeção própria.

    Parameters
    ----------
    grupo : str
        Grupo projetado.
    trimestres : list of str
        Trimestres.
    prev : array_like
        Projeção do grupo, % a.a.
    ed : dict
        Saída de `edicao_ipca`.

    Returns
    -------
    dict
        Trimestre → (valor do bloco, valor do bloco no satélite de IPCA, peso
        do grupo no bloco), só onde a edição de IPCA tem o trimestre.
    """
    from qpm.modelo import PESOS_GRUPOS as w
    var, (a, b) = BLOCO[grupo]
    peso = w[grupo] / (w[a] + w[b])
    out = {}
    for t, v in zip(trimestres, prev):
        q = pd.Period(t, freq="Q")
        if q not in ed["grupos"].index:
            continue
        g = ed["grupos"].loc[q]
        base = ed["bloco"][var].get(t, (w[a] * g[a] + w[b] * g[b]) / (w[a] + w[b]))
        out[t] = (float(base + peso * (v - g[grupo])), float(base), peso)
    return out


def desvios(av, meses):
    """Desvio do erro por trimestre à frente, pela avaliação.

    Parameters
    ----------
    av : dict
        Saída de `avaliar` (também como lida de uma edição, com chaves de texto).
    meses : int
        Meses já divulgados do primeiro trimestre, que não têm erro.

    Returns
    -------
    list of float
        `H` valores, p.p. a.a.
    """
    a = {int(h): v["modelo"] for h, v in av.items()}
    dp = [float(np.interp(k, HORIZONTES, [a[h] for h in HORIZONTES])) for k in range(1, H + 1)]
    dp[0] *= ((3 - meses) / 3) ** 0.5
    return dp


def outro_grupo(grupo, arq, mes, edicao):
    """Projeção de outro satélite de grupo, para trocar os dois grupos do bloco.

    Só vale se ele passou no critério e usa os mesmos dados: o mesmo último
    IPCA e a mesma edição do satélite de IPCA.

    Parameters
    ----------
    grupo : str
        Grupo do outro satélite.
    arq : pathlib.Path
        Última edição dele.
    mes : str
        Último mês de IPCA (``"2026-11"``).
    edicao : str or None
        Edição do satélite de IPCA em uso.

    Returns
    -------
    dict or None
        ``grupo``, ``prev`` (trimestre → % a.a.) e ``av``; ``None`` se não vale.
    """
    if edicao is None or not Path(arq).exists():
        return None
    e = json.loads(Path(arq).read_text())
    k = e.get("chave") or {}
    if k.get("ipca") != mes or k.get("edicao_ipca") != edicao or e["avaliacao"]["status"] != "passa":
        return None
    d = e["dados"]
    return {"grupo": grupo, "prev": dict(zip(d["trimestres"], d["grupo"])), "av": d["avaliacao"]}


def montar(ficha, grupo, real, mensais, prev, av, ed, extra=(), graf_extra=(), resumo=(), informacao=None, fontes=None,
           avisos=(), dados=None, nota="", nota_av="", em_curso=True, chave_extra=None,
           outro=None, sugerir=True):
    """Monta a edição de um satélite de grupo do IPCA.

    As sugestões só saem se a avaliação passa no critério e há uma edição do
    satélite de IPCA.

    Parameters
    ----------
    ficha : dict
        Ficha do satélite.
    grupo : str
        Grupo projetado.
    real : pandas.Series
        Grupo observado, trimestral, % a.a.
    mensais : dict of pandas.Series
        Variação mensal dos quatro grupos, %.
    prev : array_like
        Projeção desde o trimestre seguinte ao último completo, % a.a.
    av : dict
        Saída de `avaliar`.
    ed : dict or None
        Saída de `edicao_ipca`.
    extra, graf_extra : sequence of dict
        Tabelas e gráficos próprios do satélite.
    resumo : sequence of str
        Frases próprias, depois da principal.
    informacao, fontes, avisos, dados
        Como em `fpas.satelite.edicao`.
    nota, nota_av : str
        Notas da tabela de projeção e da avaliação.
    em_curso : bool, default True
        Refazer o trimestre em curso com os meses divulgados
        (`meses_em_curso`); ``False`` se `prev` já os traz.
    chave_extra : dict, optional
        Informação própria do satélite que também gera edição nova.
    outro : dict, optional
        Saída de `outro_grupo`: a sugestão troca os dois grupos do bloco.
    sugerir : bool, default True
        ``False`` se a sugestão deste grupo sai por outro satélite.

    Returns
    -------
    dict
        Edição (`fpas.satelite.edicao`).
    """
    ult = real.index[-1]
    prev0 = np.array(prev, float)
    prev, meses = meses_em_curso(mensais[grupo], ult, prev0)
    if not em_curso:
        prev = prev0
    tri = [str(ult + k) for k in range(1, H + 1)]
    var, _ = BLOCO[grupo]
    bl = trocar_grupo(grupo, tri, prev, ed) if ed else {}
    dp = desvios(av, meses)
    nome_v = {"DLA_CPIN": "Não-núcleo", "DLA_CPIX": "Núcleo"}[var]
    br = lambda v, d=1: f"{v:.{d}f}".replace(".", ",").replace("-", "−")  # noqa: E731
    lin = [[t, v, v - 1.645 * s, v + 1.645 * s, float(ed["grupos"][grupo].get(pd.Period(t, freq="Q"), np.nan)) if t in bl else None,
            bl[t][0] if t in bl else None, bl[t][1] if t in bl else None] for t, v, s in zip(tri, prev, dp)]
    tab = fs.tabela(f"{ROTULOS[grupo]}: projeção", ["Trimestre", "Projeção", "Faixa de 90%: de", "até", "Satélite de IPCA",
                    f"{nome_v} com este grupo", f"{nome_v} no satélite de IPCA"], lin,
                    f"Tri anualizado e dessazonalizado, %. {tri[0]} com {meses} de 3 meses divulgados. {nota}".strip(), 1, "projecao")
    hist = real.iloc[-16:]
    g = fs.grafico(f"{ROTULOS[grupo]}, tri anualizado e dessazonalizado", [str(q) for q in hist.index] + tri, [
        {"nome": "observado", "valores": [round(float(v), 2) for v in hist] + [None] * H},
        {"nome": "projeção", "valores": [None] * 15 + [round(float(hist.iloc[-1]), 2)] + [round(float(v), 2) for v in prev],
         "inferior": [None] * 16 + [round(l[2], 2) for l in lin], "superior": [None] * 16 + [round(l[3], 2) for l in lin]},
        *([{"nome": "satélite de IPCA", "estilo": "tracejado",
            "valores": [None] * 16 + [None if l[4] is None else round(l[4], 2) for l in lin]}] if bl else []),
    ], "% a.a.", "Faixa de 90% pelo erro fora da amostra.", "projecao")
    ok = passa(av)
    ate = f"dados até {mensais[grupo].dropna().index[-1]:%m/%Y}"
    sug, og = [], outro["grupo"] if outro else None
    bo = trocar_grupo(og, tri, [outro["prev"][t] for t in tri], ed) if outro and ed and all(t in outro["prev"] for t in tri) else {}
    do = desvios(outro["av"], meses) if bo else [0.0] * H
    for t, v, s, so in zip(tri, prev, dp, do):
        if not (ok and sugerir and t in bl):
            continue
        valor, amp, fonte = bl[t][0], s * bl[t][2], f"satélite de {ficha['nome'].lower()}, {ate}"
        det = f"{ROTULOS[grupo].lower()} a {br(v)}%; o outro grupo do satélite de IPCA"
        if bo:      # as duas trocas partem da mesma base; erros tratados como independentes
            valor += bo[t][0] - bo[t][1]
            amp = float(np.hypot(amp, so * bo[t][2]))
            fonte = f"satélites de {ficha['nome'].lower()} e de {ROTULOS[og].lower()}, {ate}"
            det = f"{ROTULOS[grupo].lower()} a {br(v)}% e {ROTULOS[og].lower()} a {br(outro['prev'][t])}%"
        sug.append(fs.sugestao(var, t, valor, fonte, det, (valor - 1.645 * amp, valor + 1.645 * amp),
                               None if not bo else f"com {ROTULOS[og].lower()}"))
    avisos = list(avisos)
    if not ed:
        avisos.append("Sem edição do satélite de IPCA: não há sugestão para o QPM.")
    elif ok and sugerir and grupo == "adm" and not bo:
        avisos.append("Sugestão sem o satélite de alimentos, que ainda não tem edição com o mesmo IPCA.")
    elif not ok:
        avisos.append("Sem sugestões para o QPM: a projeção não passou no critério.")
    mes = f"{mensais[grupo].dropna().index[-1]:%Y-%m}"
    frase = f"{ROTULOS[grupo]}: {br(prev[0])}% a.a. em {tri[0]} e {br(float(np.mean(prev[1:])))}% na média dos três trimestres seguintes"
    chave = {"ipca": mes, "edicao_ipca": ed["edicao"] if ed else None, **(chave_extra or {})}
    return fs.edicao(ficha, mes, "independente", chave, [frase, *resumo], [tab, *extra], [g, *graf_extra],
                     resumo_avaliacao(ficha, av, nota_av), sug, informacao, {k: str(v) for k, v in (fontes or {}).items()}, avisos,
                     {"trimestres": tri, "grupo": [round(float(v), 3) for v in prev], "avaliacao": av, **(dados or {})},
                     origem=f"IPCA até {mes}")

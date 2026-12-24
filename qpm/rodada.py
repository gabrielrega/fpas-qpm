"""Rodada automática: baixa os dados, filtra, projeta o cenário base do modelo
e grava a vintage e os dados do painel.

Uso: ``python -m qpm.rodada [--forcar]``
Só grava uma vintage nova quando a base de dados mudou (ou com --forcar).
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import brutos

from . import chave_vintage, dados, decomposicao, leque, motor
from . import modelo as M

RAIZ = Path(__file__).resolve().parent.parent
VINTAGES = RAIZ / "vintages"
SITE_DADOS = RAIZ / "site" / "data"
HORIZONTE = 16
DECOMPOR_DESDE = "2015Q1"
ARQUIVOS_MODELO = ["qpm/modelo.py", "qpm/motor.py", "qpm/leque.py", "qpm/decomposicao.py",
                   "blocos/mercado.py", "blocos/pib_nominal.py", "blocos/trabalho.py", "blocos/jusante.py",
                   "blocos/inflacao_grupos.py", "blocos/demanda_oferta.py", "blocos/contas_fiscais.py", "blocos/juros_mercado.py", "blocos/contas_externas.py", "blocos/energia.py"]
"""Arquivos cujo código (sem documentação) entra na assinatura da vintage."""

CONTAS_DA_RODADA = ("HORIZONTE", "filtrar", "estimar", "pib_do_ano", "tabela_anual", "series_exibidas", "montar_estado")
"""Partes deste módulo que fazem a projeção e também entram na assinatura; o resto só baixa, compara e grava."""

MOSTRAR = list(M.ROTULOS)


def _r(a, n=4):
    return [None if (x is None or not np.isfinite(x)) else round(float(x), n) for x in a]


def filtrar(sol, base: pd.DataFrame, borda: pd.DataFrame | None = None, desvios=None, observaveis=None) -> dict:
    """Filtro e suavizador de Kalman sobre o histórico e a borda irregular.

    O histórico (`base`) vai até o último trimestre com PIB. A borda
    (`dados.borda`) traz os trimestres seguintes com o que já saiu deles; o
    filtro usa tudo junto (ADR 0043). O câmbio nominal ``L_S`` (100·log da
    PTAX) é observado a partir do último trimestre com câmbio real observado:
    antes dele seria redundante com ``L_Z`` e a inflação.

    Parameters
    ----------
    sol : motor.Solucao
        Forma reduzida (ou objeto com ``modelo``, ``c``, ``P`` e ``Q``).
    base : pandas.DataFrame
        Base trimestral de `dados.montar`, nas unidades do modelo, com a coluna
        ``PTAX`` (R$/US$, média do trimestre) se houver.
    borda : pandas.DataFrame, optional
        Saída de `dados.borda` (colunas `modelo.OBSERVAVEIS` e ``L_S``, nas
        unidades do modelo). Vazia ou ``None``: sem borda.
    desvios : dict, optional
        Desvios dos choques. Padrão: `modelo.CHOQUES`.
    observaveis : list of str, optional
        Observáveis do filtro (sem ``L_S``). Padrão: `modelo.OBSERVAVEIS`; a
        avaliação ex post passa as da vintage da rodada.

    Returns
    -------
    dict
        ``xs``: estado suavizado do histórico, T × n, trimestral, nas unidades
        do modelo; ``P0``: covariância suavizada do estado no último trimestre
        do histórico (n × n); ``borda``: choques implícitos nos k trimestres da
        borda (k × m, para `motor.projetar`); ``cov_borda``: covariâncias
        suavizadas desses trimestres (k × n × n, para `leque.covariancias`).
    """
    m = sol.modelo
    obs = list(observaveis or M.OBSERVAVEIS) + ["L_S"]
    h = base.reindex(columns=obs).astype(float)
    if "PTAX" in base:
        h["L_S"] = 100 * np.log(base["PTAX"].astype(float))
    b = (borda if borda is not None else pd.DataFrame(columns=obs)).reindex(columns=obs).astype(float)
    Y = pd.concat([h, b]).to_numpy(float)
    T, k = len(h), len(b)
    # L_S só a partir do último trimestre com câmbio real observado
    il = obs.index("L_S")
    com_z = np.flatnonzero(np.isfinite(Y[:, obs.index("L_Z")])) if "L_Z" in obs else []
    corte = com_z[-1] if len(com_z) else T - 1
    Y[:corte, il] = np.nan
    xs_all, Ps = motor.kalman(sol, Y, obs, desvios=desvios, covs=True)
    from .decomposicao import choques_suavizados
    out = {"xs": xs_all[:T], "P0": Ps[T - 1].copy(),
           "borda": np.zeros((0, len(m.choques))), "cov_borda": np.zeros((0, *Ps.shape[1:]))}
    if k:
        out["borda"] = choques_suavizados(sol, xs_all)[T:]
        out["cov_borda"] = Ps[T:].copy()
    return out


def estimar(base: pd.DataFrame, cov_final=False, borda=None):
    """Resolve o modelo e filtra a base.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral de `dados.montar`, nas unidades do modelo.
    cov_final : bool, default False
        Se verdadeiro, devolve também a covariância do estado no último
        trimestre do histórico (`qpm.leque`).
    borda : pandas.DataFrame, optional
        Borda irregular (`dados.borda`). Com ela, devolve também o resultado
        completo de `filtrar`.

    Returns
    -------
    m : motor.Modelo
        Forma estrutural.
    sol : motor.Solucao
        Forma reduzida.
    xs : numpy.ndarray
        Estado suavizado do histórico, T × n, trimestral. O câmbio nominal
        (``L_S``) é observado (PTAX) a partir do último trimestre com câmbio
        real; nos anteriores, é só a identidade.
    P0 : numpy.ndarray
        Só com ``cov_final=True``: covariância n × n do estado no último
        trimestre, nas unidades do modelo ao quadrado.
    f : dict
        Só com `borda`: saída de `filtrar` (choques e covariâncias da borda).
    """
    m = motor.ler_modelo()
    sol = motor.resolver(m)
    f = filtrar(sol, base, borda)
    out = [m, sol, f["xs"]]
    if cov_final:
        out.append(f["P0"])
    if borda is not None:
        out.append(f)
    return tuple(out)


def pib_do_ano(trimestres, nivel, ibge) -> dict:
    """Crescimento anual do PIB na definição do IBGE, sem ajuste sazonal (ADR 0081).

    Os trimestres publicados entram com o índice do IBGE. Os demais são o mesmo
    trimestre do ano anterior vezes a variação em 4 trimestres da série
    dessazonalizada, com o dia a mais do 1º trimestre dos anos bissextos (que
    sai no ano seguinte).

    Parameters
    ----------
    trimestres : list of str
        Trimestres do histórico e da projeção.
    nivel : array_like
        Nível do PIB dessazonalizado, em qualquer base, alinhado.
    ibge : dict
        Saída de `dados.pib_ibge`.

    Returns
    -------
    dict
        Ano → crescimento da média anual, %, onde houver os dois anos inteiros.
    """
    n = [ibge["nsa"].get(q) for q in trimestres]
    for i, q in enumerate(trimestres):
        if n[i] is None and i >= 4 and n[i - 4] is not None:
            a = int(q[:4])
            dia = ((a % 4 == 0) - (a % 4 == 1)) if q.endswith("Q1") else 0
            n[i] = n[i - 4] * nivel[i] / nivel[i - 4] * math.exp(ibge["bissexto"] * dia / 100)
    soma = {}
    for q, v in zip(trimestres, n):
        if v is not None:
            soma.setdefault(int(q[:4]), []).append(v)
    return {a: (sum(v) / sum(soma[a - 1]) - 1) * 100 for a, v in soma.items()
            if len(v) == 4 and len(soma.get(a - 1, [])) == 4}


def tabela_anual(trimestres, series, ibge=None):
    """Tabela anual a partir de séries trimestrais na unidade exibida.

    Parameters
    ----------
    trimestres : list of str
        Trimestres (``"2026Q3"``), histórico e projeção juntos.
    series : dict of list
        ``DLA_GDP`` (PIB, % a.a. tri anualizado), ``D4L_CPI`` (IPCA 12 meses, %),
        ``RS`` (Selic, % a.a.), ``S`` (R$/US$) e ``L_GDP_GAP`` (hiato, %),
        alinhadas a `trimestres`.
    ibge : dict, optional
        Saída de `dados.pib_ibge`: o PIB do ano sai na definição do IBGE
        (`pib_do_ano`). Sem ele (vintages até a 1.36.0), é a média da série
        dessazonalizada.

    Returns
    -------
    list of dict
        Uma linha por ano completo, com ``pib`` (crescimento da média anual,
        %), ``ipca`` (dezembro sobre dezembro, dessazonalizado, %: a soma das
    variações mensais do ano), ``selic_4t`` (média do 4º tri,
        % a.a.), ``cambio_4t`` (média do 4º tri, R$/US$) e ``hiato_medio`` (%).
        A mesma conta está em ``site/motor.js``.
    """
    df = pd.DataFrame(series, index=pd.PeriodIndex(trimestres, freq="Q"))
    # Nível do PIB a partir das taxas trimestrais anualizadas
    nivel = (1 + df["DLA_GDP"] / 100) ** 0.25
    nivel = nivel.fillna(1).cumprod()
    oficial = pib_do_ano(trimestres, nivel.tolist(), ibge) if ibge else {}
    ano = df.index.year
    linhas = []
    for a in sorted(set(ano)):
        q = df[ano == a]
        if len(q) < 4:
            continue
        ant = nivel[ano == a - 1]
        pib = (nivel[ano == a].mean() / ant.mean() - 1) * 100 if len(ant) == 4 else None
        pib = oficial.get(int(a), pib)
        linhas.append({
            "ano": int(a),
            "pib": None if pib is None else round(pib, 2),
            "ipca": round(float(q["D4L_CPI"].iloc[-1]), 2),
            "selic_4t": round(float(q["RS"].iloc[-1]), 2),
            "cambio_4t": round(float(q["S"].iloc[-1]), 3),
            "hiato_medio": round(float(q["L_GDP_GAP"].mean()), 2),
        })
    return linhas


def series_exibidas(m, X, extra_s=None):
    """Séries do painel na unidade exibida.

    Parameters
    ----------
    m : motor.Modelo
        Forma estrutural (para os índices das variáveis).
    X : numpy.ndarray
        Estado ou projeção, trimestral, nas unidades do modelo.
    extra_s : array_like, optional
        Câmbio nominal (R$/US$) para substituir o reconstruído pelo modelo (no
        histórico, a PTAX observada).

    Returns
    -------
    dict of list
        Uma lista por variável de `modelo.ROTULOS` que exista no modelo de `m`,
        mais ``S`` (R$/US$), arredondadas a 4 casas, com ``None`` onde não há
        valor finito. Uma vintage antiga não tem as variáveis criadas depois
        dela (``PRIM_T`` antes da 1.10.0, por exemplo), e elas ficam de fora,
        como no painel (`site/motor.js` usa os rótulos da própria vintage).
    """
    out = {}
    for v in MOSTRAR:
        if v not in m.variaveis:
            continue
        out[v] = _r(motor.exibir(v, X[:, m.idx(v)], m))
    out["S"] = _r(motor.exibir("S", X[:, m.idx("L_S")], m))
    if extra_s is not None:
        out["S"] = _r(extra_s)
    return out


def montar_estado(base, m, sol, xs, vintage, meta, parcial, P0=None, jusante=None, borda=None, conhecido=None, ibge=None):
    """Monta o ``estado.json`` da vintage.

    Parameters
    ----------
    base : pandas.DataFrame
        Base trimestral nas unidades do modelo.
    m : motor.Modelo
        Forma estrutural.
    sol : motor.Solucao
        Forma reduzida.
    xs : numpy.ndarray
        Estado suavizado (T × n).
    vintage : str
        Nome da vintage.
    meta : dict
        Metadados de `dados.baixar` (fontes).
    parcial : dict
        Saída de `dados.parcial`.
    P0 : numpy.ndarray, optional
        Covariância do estado no último trimestre (`estimar` com
        ``cov_final=True``). Sem ela, a vintage sai sem leque de incerteza.
    jusante : dict, optional
        Insumos dos blocos a jusante (`blocos.jusante.insumos`). Com eles, a
        vintage grava ``jusante_insumos`` e ``jusante_base`` (PIB nominal e
        desemprego da base).
    borda : dict, optional
        Borda irregular: ``choques`` e ``covs`` (de `filtrar`), ``observado``
        (`dados.borda`, DataFrame nas unidades do modelo) e ``meses``. A base
        passa pelos dados já divulgados dos primeiros trimestres da projeção, e
        a vintage grava tudo em ``borda`` e em ``solucao`` (``borda`` e
        ``cov_borda``) para o congelamento e a avaliação refazerem a conta.
    conhecido : dict, optional
        Saída de `dados.mercado_conhecido`, gravada em ``mercado_conhecido``.
    ibge : dict, optional
        Saída de `dados.pib_ibge`, gravada em ``pib_ibge``.

    Returns
    -------
    dict
        Tudo o que a interface e o congelamento precisam: trimestres do
        histórico e da projeção (`HORIZONTE` trimestres), solução (c, P, Q, x0,
        J dos choques antecipados, a covariância P0 e, com borda, os choques e
        as covariâncias da borda), séries exibidas do histórico e da base, tabela
        anual, leque de incerteza da base (`qpm.leque`), decomposição por
        choques do histórico (`qpm.decomposicao`, desde `DECOMPOR_DESDE`),
        tunáveis, fontes, parâmetros e desvios dos choques.
    """
    T = base.index[-1]
    trim_hist = [str(q) for q in base.index]
    trim_proj = [str(T + i) for i in range(1, HORIZONTE + 1)]
    choques_b = None if not borda or not len(borda["choques"]) else np.asarray(borda["choques"], float)
    covs_b = None if choques_b is None else np.asarray(borda["covs"], float)
    Xb, _ = motor.projetar(sol, xs[-1], HORIZONTE, borda=choques_b)

    hist = series_exibidas(m, xs, extra_s=base["PTAX"].to_numpy())
    proj = series_exibidas(m, Xb)
    obs = {v: _r(motor.exibir(v, base[v].to_numpy())) for v in M.OBSERVAVEIS if v != "L_GDP" and v != "L_Z"}

    anual = tabela_anual(trim_hist + trim_proj,
                         {k: hist[k] + proj[k] for k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]}, ibge)
    from blocos.mercado import anual_mercado
    mercado = anual_mercado(trim_hist + trim_proj, {k: hist[k] + proj[k] for k in ["D4L_CPI", "RS", "S"]},
                            (conhecido or {}).get("anos"))

    solucao = {"c": _r(sol.c, 10), "P": [_r(l, 10) for l in sol.P],
               "Q": [_r(l, 10) for l in sol.Q], "x0": _r(xs[-1], 8)}
    if getattr(sol, "J", None) is not None:
        solucao["J"] = [_r(l, 10) for l in sol.J]
    extras = {}
    if choques_b is not None:
        solucao["borda"] = [_r(l, 10) for l in choques_b]
        solucao["cov_borda"] = [[_r(l, 10) for l in c] for c in covs_b]
        ob = borda["observado"]
        extras["borda"] = {
            "trimestres": [str(q) for q in ob.index],
            "observado": {v: _r(ob[v].to_numpy(float), 6) for v in ob.columns if np.isfinite(ob[v].to_numpy(float)).any()},
            "meses": borda.get("meses", {}),
        }
    if P0 is not None:
        solucao["P0"] = [_r(l, 10) for l in P0]
        comb = {k: hist[k] + proj[k] for k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]}
        extras["leque_base"] = leque.leque(sol, P0, Xb, trim_hist, trim_proj, comb, MOSTRAR + ["S"], inicio=covs_b)
    dec = decomposicao.para_estado(sol, xs, DECOMPOR_DESDE, trim_hist)
    extras["decomposicao"] = dec
    extras["decomposicao_base"] = decomposicao.projecao(sol, dec, np.zeros((HORIZONTE, len(m.choques))), borda=choques_b)
    if jusante:
        from blocos import jusante as J
        extras["jusante_insumos"] = jusante
        extras["jusante_base"] = J.calcular(jusante, trim_hist, trim_proj, hist, proj, anual)

    return {
        "vintage": vintage,
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "repo": os.environ.get("GITHUB_REPOSITORY", ""),
        "ultimo_trimestre": str(T),
        "trimestres_hist": trim_hist,
        "trimestres_proj": trim_proj,
        "variaveis": m.variaveis,
        "choques": m.choques,
        "taxas_log": M.TAXAS_LOG,
        "niveis_log": M.NIVEIS_LOG,
        "tunaveis": M.TUNAVEIS,
        "rotulos": dict(M.ROTULOS, S="Câmbio R$/US$ (média do tri)"),
        "solucao": solucao,
        "hist": hist,
        "observado": obs,
        "base": proj,
        "anual_base": anual,
        "anual_mercado_base": mercado,
        "parcial": parcial,
        "fontes": meta["fontes"],
        "parametros": M.PARAMETROS,
        "desvios_choques": M.CHOQUES,
        "grupos_choques": M.GRUPOS_CHOQUES,
        "observaveis": M.OBSERVAVEIS,
        **({"mercado_conhecido": conhecido} if conhecido else {}),
        **({"pib_ibge": ibge} if ibge else {}),
        **extras,
    }


def mudancas(novo, velho):
    """O que mudou no cenário base desde a vintage anterior.

    Parameters
    ----------
    novo : dict
        Estado da vintage nova.
    velho : dict or None
        Estado da vintage anterior.

    Returns
    -------
    dict or None
        Diferenças anuais da base (mesmas chaves de `tabela_anual`), revisão do
        hiato, do juro neutro, do hiato do câmbio real e do crescimento potencial
        no último trimestre comum, e os trimestres novos. ``None`` na primeira
        vintage.
    """
    if not velho:
        return None
    out = {"vintage_anterior": velho["vintage"], "anual": [], "ultimo_trimestre": {}}
    va = {l["ano"]: l for l in velho.get("anual_base", [])}
    for l in novo["anual_base"]:
        if l["ano"] in va:
            d = {"ano": l["ano"]}
            for k in ["pib", "ipca", "selic_4t", "cambio_4t", "hiato_medio"]:
                a, b = l.get(k), va[l["ano"]].get(k)
                d[k] = None if a is None or b is None else round(a - b, 3)
            out["anual"].append(d)
    # Revisão do hiato e do juro neutro estimados para o último trimestre comum
    th = velho["trimestres_hist"]
    comum = velho["ultimo_trimestre"]
    if comum in novo["trimestres_hist"]:
        i_n = novo["trimestres_hist"].index(comum); i_v = th.index(comum)
        for v in ["L_GDP_GAP", "RR_BAR", "L_Z_GAP", "DLA_GDP_BAR"]:
            a, b = novo["hist"][v][i_n], velho["hist"][v][i_v]
            out["ultimo_trimestre"][v] = {"trimestre": comum, "novo": a, "anterior": b,
                                          "revisao": None if a is None or b is None else round(a - b, 3)}
    novos = novo["trimestres_hist"][novo["trimestres_hist"].index(comum) + 1:] if comum in novo["trimestres_hist"] else []
    out["trimestres_novos"] = novos
    return out


def codigo_sem_documentacao(caminho: Path, nomes=None) -> str:
    """Código de um módulo sem docstrings nem comentários.

    Usado na assinatura da vintage: mudar só a documentação de
    ``qpm/modelo.py`` ou ``qpm/motor.py`` não pode gerar vintage nova.

    Parameters
    ----------
    caminho : pathlib.Path
        Arquivo Python.
    nomes : sequence of str, optional
        Só estas funções e constantes do módulo. Padrão: o módulo inteiro.

    Returns
    -------
    str
        Código normalizado por ``ast.unparse``, sem comentários e sem nenhuma
        string solta usada como documentação (de módulo, classe, função ou
        atributo).
    """
    arv = ast.parse(caminho.read_text())
    if nomes is not None:
        def nome(no):
            return no.targets[0].id if isinstance(no, ast.Assign) and isinstance(no.targets[0], ast.Name) else getattr(no, "name", None)
        partes = {nome(no): no for no in arv.body}
        arv.body = [partes[n] for n in nomes]
    for no in ast.walk(arv):
        corpo = getattr(no, "body", None)
        if isinstance(corpo, list):
            corpo = [c for c in corpo if not (isinstance(c, ast.Expr) and isinstance(c.value, ast.Constant)
                                              and isinstance(c.value.value, str))]
            no.body = corpo or [ast.Pass()]
    return ast.unparse(arv)


def codigo_do_modelo(raiz=None) -> str:
    """Código que faz a projeção, sem documentação.

    Parameters
    ----------
    raiz : pathlib.Path, optional
        Raiz do repositório (padrão: a deste pacote).

    Returns
    -------
    str
        `ARQUIVOS_MODELO` inteiros e `CONTAS_DA_RODADA` deste módulo.
    """
    raiz = raiz or RAIZ
    return ("".join(codigo_sem_documentacao(raiz / f) for f in ARQUIVOS_MODELO)
            + codigo_sem_documentacao(raiz / "qpm" / "rodada.py", CONTAS_DA_RODADA))


SATELITES_DA_RODADA = ["trabalho", "curva", "contas_externas", "safra", "combustiveis"]
"""Satélites cuja última edição a rodada lê (blocos a jusante: desemprego,
juros de mercado e contas externas). Uma edição nova deles também gera vintage
(ADR 0047)."""


def partes_da_assinatura(csv: str, borda_csv: str = "", raiz=None) -> dict:
    """Componentes da assinatura da vintage, cada um com seu próprio hash.

    Parameters
    ----------
    csv : str
        Base trimestral em CSV (6 casas).
    borda_csv : str, default ""
        Borda irregular em CSV (6 casas).
    raiz : pathlib.Path, optional
        Raiz do repositório (padrão: a deste pacote).

    Returns
    -------
    dict
        ``dados`` (base e borda), ``satelites`` (últimas edições de
        `SATELITES_DA_RODADA`) e ``codigo`` (código do modelo sem
        documentação): 16 primeiros caracteres do SHA-256 de cada um.
    """
    raiz = raiz or RAIZ
    h = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
    sat = ""
    for nome in SATELITES_DA_RODADA:
        f = raiz / "satelites" / nome / "saida" / "ultima.json"
        sat += nome + ":" + (hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else "-") + ";"
    return {"dados": h(csv + borda_csv), "satelites": h(sat), "codigo": h(codigo_do_modelo(raiz))}


def motivo(partes: dict, anteriores: dict | None, forcada: bool = False) -> list:
    """Por que a vintage foi gravada: o que mudou desde a anterior.

    Parameters
    ----------
    partes : dict
        Saída de `partes_da_assinatura` desta rodada.
    anteriores : dict or None
        A mesma coisa da vintage anterior (``assinaturas.json``), se houver.
    forcada : bool, default False
        Rodada com ``--forcar``.

    Returns
    -------
    list of str
        Componentes que mudaram (``"dados"``, ``"satelites"``, ``"codigo"``);
        ``["desconhecido"]`` sem a assinatura anterior; ``["forcada"]`` quando
        nada mudou e a rodada foi forçada.
    """
    if not anteriores:
        return ["desconhecido"]
    m = [k for k in ("dados", "satelites", "codigo") if partes.get(k) != anteriores.get(k)]
    return m or (["forcada"] if forcada else [])


def assinatura(csv: str, borda_csv: str = "", satelites: str = "") -> str:
    """Assinatura da vintage: dados, satélites lidos pela rodada e código do modelo.

    A vintage muda quando mudam os dados, a última edição de um satélite que a
    rodada lê (`SATELITES_DA_RODADA`) ou o próprio modelo (equações,
    calibração, motor, leque, decomposição e blocos a jusante), e não quando
    muda só a documentação.

    Parameters
    ----------
    csv : str
        Base trimestral em CSV (valores com 6 casas).
    borda_csv : str, default ""
        Borda irregular em CSV (`dados.borda`, 6 casas): os dados parciais do
        trimestre em curso também geram vintage nova.
    satelites : str, default ""
        Hash das últimas edições dos satélites lidos pela rodada
        (``partes_da_assinatura(...)["satelites"]``).

    Returns
    -------
    str
        Primeiros 16 caracteres do SHA-256 da base, da borda, dos satélites e
        do código, sem documentação (`codigo_do_modelo`).
    """
    return hashlib.sha256((csv + borda_csv + codigo_do_modelo() + satelites).encode()).hexdigest()[:16]


def _ultima_vintage():
    if not VINTAGES.exists():
        return None
    vs = sorted((p for p in VINTAGES.iterdir() if (p / "estado.json").exists()), key=lambda p: chave_vintage(p.name))
    return vs[-1] if vs else None


def main(argv=None):
    """Rodada automática: baixa, filtra, projeta e grava a vintage.

    Só grava quando a assinatura (base de dados, satélites lidos pela rodada e
    código do modelo, ver `assinatura`) mudou, salvo com ``--forcar``. Uma
    vintage nunca é sobrescrita: a segunda do mesmo dia recebe sufixo. Grava
    também o que mudou (``assinaturas.json`` e ``motivo`` no estado).

    Parameters
    ----------
    argv : list of str, optional
        Argumentos da linha de comando (``--forcar``).

    Returns
    -------
    int
        Código de saída (0 em caso de sucesso).
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--forcar", action="store_true")
    args = ap.parse_args(argv)

    bruto, meta = dados.baixar()
    base = dados.montar(bruto)
    obs_b, meses_b = dados.borda(bruto, base.index[-1])
    csv = base.round(6).to_csv()
    borda_csv = obs_b.round(6).to_csv() if len(obs_b) else ""
    partes = partes_da_assinatura(csv, borda_csv)
    h = assinatura(csv, borda_csv, partes["satelites"])

    ult = _ultima_vintage()
    if ult and not args.forcar and (ult / "hash.txt").read_text().strip() == h:
        print(f"dados sem mudança desde {ult.name}; nada a fazer")
        return 0

    # Nome da vintage: data de hoje; se já houver uma, recebe sufixo (-2, -3...)
    # para nunca sobrescrever um registro gravado
    vintage = dt.date.today().isoformat()
    n = 2
    while (VINTAGES / vintage).exists():
        vintage = f"{dt.date.today().isoformat()}-{n}"
        n += 1
    m, sol, xs, P0, f = estimar(base, cov_final=True, borda=obs_b)
    from blocos import jusante as J
    jus = J.insumos(base, [str(q) for q in base.index], _r(xs[:, m.idx("L_GDP_GAP")]), J.ler_satelite_trabalho(),
                    hist=series_exibidas(m, xs))
    for a in jus["avisos"]:
        print("aviso:", a)
    bor = {"choques": f["borda"], "covs": f["cov_borda"], "observado": obs_b, "meses": meses_b} if len(obs_b) else None
    estado = montar_estado(base, m, sol, xs, vintage, meta, dados.parcial(bruto, base.index[-1]), P0=P0, jusante=jus,
                           borda=bor, conhecido=dados.mercado_conhecido(bruto), ibge=dados.pib_ibge(bruto, base.index[-1]))
    velho = json.loads((ult / "estado.json").read_text()) if ult else None
    estado["mudancas"] = mudancas(estado, velho)
    ant = json.loads((ult / "assinaturas.json").read_text()) if ult and (ult / "assinaturas.json").exists() else None
    estado["motivo"] = motivo(partes, ant, args.forcar)

    pasta = VINTAGES / vintage
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "base.csv").write_text(csv)
    if borda_csv:
        (pasta / "borda.csv").write_text(borda_csv)
    (pasta / "hash.txt").write_text(h + "\n")
    (pasta / "assinaturas.json").write_text(json.dumps(partes) + "\n")
    (pasta / "estado.json").write_text(json.dumps(estado, ensure_ascii=False))
    (pasta / brutos.ARQUIVO).write_text(json.dumps(brutos.manifesto(), indent=0) + "\n")
    print(f"vintage {vintage} gravada (último trimestre {estado['ultimo_trimestre']}; motivo: {', '.join(estado['motivo']) or '-'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

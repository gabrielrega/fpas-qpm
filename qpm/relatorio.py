"""Relatório da rodada: documento da projeção da casa congelada.

Uso: ``python -m qpm.relatorio rodadas/<arquivo>.resultado.json [--sem-focus]``

Grava, ao lado do resultado:
- <arquivo>.relatorio.md   : o relatório (Padrão Macro: vírgula decimal, taxas
  com 1 casa, sinal explícito nas diferenças, p.p., fonte e data nas tabelas);
- <arquivo>.relatorio.html : a mesma coisa em página imprimível;
- <arquivo>.focus.json     : o Focus usado na comparação, guardado no momento
  em que o relatório foi feito (o congelamento roda logo depois da rodada).
O resultado congelado não é alterado.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import markdown

from fpas.formato import brasileiro

from . import dados, decomposicao
from . import modelo as M

RAIZ = Path(__file__).resolve().parent.parent
FOCUS_IND = {"IPCA": "ipca", "PIB Total": "pib", "Selic": "selic", "Câmbio": "cambio"}


# ------------------------------------------------------------------ formatos
def n(v, d=1):
    """Número no padrão brasileiro (vírgula decimal, ponto de milhar).

    Parameters
    ----------
    v : float or None
        Valor.
    d : int, default 1
        Casas decimais.

    Returns
    -------
    str
        Número formatado, ou ``"–"`` se `v` for ``None``.
    """
    if v is None:
        return "–"
    return brasileiro(v, d)


def s(v, d=1):
    """Número com sinal explícito (``+0,3``), para diferenças.

    Parameters
    ----------
    v : float or None
        Valor.
    d : int, default 1
        Casas decimais.

    Returns
    -------
    str
        Número formatado com sinal, ou ``"–"``.
    """
    if v is None:
        return "–"
    t = n(v, d)
    return t if t.startswith("-") or t == n(0, d) else "+" + t


def data_br(iso):
    """Data ISO em ``dd/mm/aaaa``.

    Parameters
    ----------
    iso : str
        Data ou data-hora ISO 8601.

    Returns
    -------
    str
        Data no formato brasileiro.
    """
    return dt.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")


# ------------------------------------------------------------------ Focus
def focus_anual(anos):
    """Medianas do Focus mais recentes para IPCA, PIB, Selic e câmbio.

    Parameters
    ----------
    anos : list of int
        Anos-calendário de referência.

    Returns
    -------
    dict
        ``{"data": "AAAA-MM-DD", "valores": {ano: {"ipca", "pib", "selic",
        "cambio"}}}``. IPCA e PIB em % no ano; Selic em % a.a. e câmbio em
        R$/US$ no fim do ano.
    """
    ini = (dt.date.today() - dt.timedelta(days=20)).isoformat()
    filtro = ("(" + " or ".join(f"Indicador eq '{i}'" for i in FOCUS_IND) + ")"
              f" and baseCalculo eq 0 and Data ge '{ini}'")
    d = dados._olinda("ExpectativasMercadoAnuais", filtro, "Indicador,Data,DataReferencia,Mediana")
    d = d.sort_values("Data").groupby(["Indicador", "DataReferencia"]).last().reset_index()
    out = {"data": str(d["Data"].max())[:10], "valores": {}}
    for _, l in d.iterrows():
        if int(l["DataReferencia"]) in anos:
            out["valores"].setdefault(str(int(l["DataReferencia"])), {})[FOCUS_IND[l["Indicador"]]] = float(l["Mediana"])
    return out


# ------------------------------------------------------------------ relatório
def montar(res: dict, est: dict, focus: dict | None) -> str:
    """Texto Markdown do relatório da rodada, no Padrão Macro.

    Parameters
    ----------
    res : dict
        Resultado congelado.
    est : dict
        Estado da vintage de base.
    focus : dict or None
        Saída de `focus_anual` (ou o ``.focus.json`` guardado).

    Returns
    -------
    str
        Relatório em Markdown: síntese, projeção anual casa × base × Focus, nota,
        tunes, ponto de partida, trajetória trimestral, método e fontes.
    """
    T = res["ultimo_trimestre"]
    ano0 = int(T[:4]) + (1 if T.endswith("Q4") else 0)
    anos = [ano0, ano0 + 1, ano0 + 2]
    from blocos.mercado import anual_mercado, ipca_exigido
    con = res.get("mercado_conhecido") or {}
    tri = est["trimestres_hist"] + est["trimestres_proj"]
    merc_casa = res.get("anual_mercado") or anual_mercado(tri, {k: est["hist"][k] + res["projecao"][k] for k in ["D4L_CPI", "RS", "S"]})
    merc_base = est.get("anual_mercado_base") or anual_mercado(tri, {k: est["hist"][k] + est["base"][k] for k in ["D4L_CPI", "RS", "S"]})
    mc, mb = {l["ano"]: l for l in merc_casa}, {l["ano"]: l for l in merc_base}
    casa = {l["ano"]: {**l, **mc.get(l["ano"], {}), "ipca": l["ipca"]} for l in res["anual"]}
    base = {l["ano"]: {**l, **mb.get(l["ano"], {}), "ipca": l["ipca"]} for l in est["anual_base"]}
    fv = (focus or {}).get("valores", {})
    fdata = data_br(focus["data"]) if focus and focus.get("data") else None
    congel = data_br(res["congelado_em"])
    fonte_tab = (f"Fonte: QPM do FPAS, rodada {res['rodada']} (vintage {res['base_vintage']}); "
                 + (f"Focus/BCB de {fdata}." if fdata else "Focus indisponível."))

    L = []
    num = iter(range(1, 20))
    sec = lambda t: L.append(f"## {next(num)}. {t}")
    L.append(f"PROJEÇÃO DA CASA · RODADA {res['rodada']}")
    ip = [casa[a]["ipca"] for a in anos[:2]]
    L.append(f"# IPCA de {n(ip[0])}% em {anos[0]} e {n(ip[1])}% em {anos[1]}; Selic de {n(casa[anos[1]]['selic_fim'], 2)}% no fim de {anos[1]}")
    L.append(f"{res['autor']} · congelada em {congel} · vintage {res['base_vintage']} (dados até {T})"
             + (f" · Focus de {fdata}" if fdata else ""))

    # Síntese factual
    a1 = anos[1]
    frases = []
    if fv.get(str(a1), {}).get("ipca") is not None:
        d = casa[a1]["ipca"] - fv[str(a1)]["ipca"]
        frases.append(f"Para {a1}, a casa projeta IPCA de {n(casa[a1]['ipca'])}%, {s(d)} p.p. em relação ao Focus "
                      f"({n(fv[str(a1)]['ipca'])}%), e PIB de {n(casa[a1]['pib'])}%"
                      + (f" contra {n(fv[str(a1)]['pib'])}% do mercado." if fv[str(a1)].get("pib") is not None else "."))
    dj = casa[a1]["ipca"] - base[a1]["ipca"]
    frases.append(f"Os {len(res['tunes'])} tunes mudaram o IPCA de {a1} em {s(dj)} p.p. e a Selic do fim de {a1} em "
                  f"{s(casa[a1]['selic_fim'] - base[a1]['selic_fim'])} p.p. em relação à base do modelo.")
    h = est["hist"]
    frases.append(f"No ponto de partida ({T}), o modelo estima hiato de {s(h['L_GDP_GAP'][-1])}% e juro real ex ante de "
                  f"{n(h['RR'][-1])}%, contra neutro de {n(h['RR_BAR'][-1])}%.")
    L.append("> **Síntese.** " + " ".join(frases))

    # 1. Projeção anual
    sec("Projeção anual")
    linhas = [("PIB (%)", "pib", "pib", 1), ("IPCA (%)", "ipca", "ipca", 1),
              ("Selic no fim do ano (%)", "selic_fim", "selic", 2), ("Câmbio, média de dezembro (R$/US$)", "cambio_dez", "cambio", 2),
              ("Hiato médio (%)", "hiato_medio", None, 1)]
    cab = "| | " + " | ".join(f"{a} casa | {a} base | {a} Focus" for a in anos) + " |"
    L.append(cab)
    L.append("|---" * (1 + 3 * len(anos)) + "|")
    for rot, k, fk, d in linhas:
        cel = []
        for a in anos:
            f = fv.get(str(a), {}).get(fk) if fk else None
            cel += [f"**{n(casa[a][k], d)}**", n(base[a][k], d), n(f, d)]
        L.append(f"| {rot} | " + " | ".join(cel) + " |")
    L.append(f"*{fonte_tab} Definições do Focus: PIB, crescimento da média anual; IPCA, dezembro sobre dezembro (casa e base "
             "dessazonalizados); Selic, meta no fim do ano; câmbio, média de dezembro. Para a casa e a base, Selic e câmbio "
             "são estimados das médias trimestrais do modelo (`blocos.mercado`), salvo onde o dado já existe (meta depois do último "
             "Copom do ano; PTAX de dezembro).*")
    x = ipca_exigido(casa[ano0]["ipca"], con.get("ipca_ano")) if (con.get("ipca_ano") or {}).get("ano") == ano0 else None
    if x:
        ia = con["ipca_ano"]
        L.append(f"**O que falta do IPCA de {ano0}.** Até {ia['ultimo'][5:]}/{ano0}, o acumulado é de {n(ia['acumulado'], 2)}%. A projeção da casa "
                 f"exige {n(x['exigido'], 2)}% {'no mês que falta' if ia['faltam'] == 1 else 'nos meses que faltam'}; a média dos dez anos anteriores é "
                 f"{n(ia['media'], 2)}%" + (", e a diferença passa de um desvio-padrão." if x["fora"] else "."))

    # Incerteza do modelo
    dps = {l["ano"]: l for l in (res.get("leque") or {}).get("anual_dp", [])}
    if dps:
        from .leque import NIVEIS
        z = NIVEIS[70]
        sec("Incerteza do modelo")
        L.append("| | " + " | ".join(f"{a}" for a in anos) + " |")
        L.append("|---" * (1 + len(anos)) + "|")
        for rot, k, d in [("PIB (%)", "pib", 1), ("IPCA (%)", "ipca", 1), ("Selic no fim do ano (%)", "selic_fim", 2),
                          ("Câmbio, média de dezembro (R$/US$)", "cambio_dez", 2)]:
            cel = []
            for a in anos:
                dp, c = dps.get(a, {}).get(k), casa[a].get(k)
                if k in (con.get("anos") or {}).get(str(a), {}):
                    cel.append("já conhecida" if k == "selic_fim" else "já conhecido")
                    continue
                cel.append(f"{n(c - z * dp, d)} a {n(c + z * dp, d)}" if dp is not None and c is not None else "–")
            L.append(f"| {rot} | " + " | ".join(cel) + " |")
        L.append("*Faixas de 70% em torno da projeção da casa, pela incerteza que o próprio modelo atribui ao ponto de partida "
                 "(filtro de Kalman) e aos choques futuros, com as variâncias calibradas. Não incluem a incerteza dos parâmetros "
                 "nem a do julgamento (`qpm.leque`).*")

    # Decomposição: por que a casa difere da base
    dec = res.get("decomposicao")
    if dec and res["tunes"]:
        sec("Por que a casa difere da base")
        proj = res["trimestres_proj"]
        q4 = [(a, proj.index(f"{a}Q4")) for a in anos if f"{a}Q4" in proj]
        for rot, v in [("IPCA 12 meses", "D4L_CPI"), ("Selic", "RS")]:
            tv = dec["tunes"].get(v, {})
            grupos = [g for g, x in tv.items() if any(abs(x[i]) >= 0.05 for _, i in q4)]
            if not grupos:
                continue
            L.append(f"**{rot}, 4º trimestre (p.p.)**")
            L.append("| Grupo de choques | " + " | ".join(str(a) for a, _ in q4) + " |")
            L.append("|---" * (1 + len(q4)) + "|")
            for g in grupos:
                L.append(f"| {g} | " + " | ".join(s(tv[g][i], 2) for _, i in q4) + " |")
            L.append("| **Total (casa − base)** | " + " | ".join(f"**{s(sum(tv[g][i] for g in tv), 2)}**" for _, i in q4) + " |")
        if res.get("origens"):
            nome = lambda k: "Julgamento" if k == "julgamento" else k.replace("|", ", ")
            qtd = {}
            for t in res["tunes"]:
                k = decomposicao.chave_origem(t)
                qtd[k] = qtd.get(k, 0) + 1
            L.append("**Efeito por origem dos tunes, 4º trimestre (p.p.)**")
            L.append("| Origem | Tunes | " + " | ".join(f"{r} {a}" for r in ("IPCA", "Selic") for a, _ in q4) + " |")
            L.append("|---" * (2 + 2 * len(q4)) + "|")
            for k, o in res["origens"].items():
                L.append(f"| {nome(k)} | {qtd.get(k, 0)} | " + " | ".join(s(o[v][i], 2) for v in ("D4L_CPI", "RS") for _, i in q4) + " |")
        L.append("*Contribuição dos choques dos tunes, propagados pelo modelo, para a diferença entre a casa e a base, nas "
                 "unidades do modelo (taxas em % a.a. contínua, próximas de p.p.; `qpm.decomposicao`).*")

    # Blocos a jusante
    jc, jb = res.get("jusante") or {}, est.get("jusante_base") or {}
    if jc.get("pib_nominal") or jc.get("trabalho"):
        sec("Contas derivadas")
        pn = {l["ano"]: l for l in jc.get("pib_nominal", [])}
        pnb = {l["ano"]: l for l in jb.get("pib_nominal", [])}
        tr = {l["ano"]: l for l in (jc.get("trabalho") or {}).get("anual", [])}
        trb = {l["ano"]: l for l in (jb.get("trabalho") or {}).get("anual", [])}
        L.append("| | " + " | ".join(f"{a} casa | {a} base" for a in anos) + " |")
        L.append("|---" * (1 + 2 * len(anos)) + "|")
        for rot, m, mb, k, d, f in [("PIB nominal (R$ tri)", pn, pnb, "pib_nominal", 2, 1e-3), ("PIB nominal (%)", pn, pnb, "nominal", 1, 1),
                                    ("Deflator (%)", pn, pnb, "deflator", 1, 1), ("Desemprego médio (%)", tr, trb, "media", 1, 1),
                                    ("Desemprego no 4º tri (%)", tr, trb, "t4", 1, 1)]:
            cel = []
            for a in anos:
                v, vb = m.get(a, {}).get(k), mb.get(a, {}).get(k)
                cel += [f"**{n(v * f, d)}**" if v is not None else "–", n(vb * f, d) if vb is not None else "–"]
            L.append(f"| {rot} | " + " | ".join(cel) + " |")
        ins = est.get("jusante_insumos") or {}
        notas = []
        if ins.get("pib_nominal"):
            p_ = ins["pib_nominal"]
            notas.append(f"deflator = IPCA médio + {n(p_['spread'], 2)} p.p. (mediana {p_['janela'][0]}–{p_['janela'][1]} da diferença "
                         f"entre deflator e IPCA médio), a partir do PIB nominal de {p_['ultimo_ano']} (IBGE, via BCB SGS 1207)")
        if ins.get("trabalho"):
            t_ = ins["trabalho"]
            sat = t_.get("satelite") or {}
            via = (f"satélite de trabalho (edição {t_.get('satelite_edicao')}) em {' e '.join(sat)}, depois " if sat else "")
            notas.append(f"desemprego pelo {via}lei de Okun do modelo sobre o hiato projetado, a partir do último dado "
                         f"({t_['ultimo']}: {n(t_['unr'][-1])}%)")
        L.append(f"*Blocos a jusante (`blocos/`), que não voltam para o modelo: {'; '.join(notas)}.*")
        for chave, titulo, colunas in [("inflacao_grupos", "Inflação por grupo (dezembro sobre dezembro, %)",
                                        [("alim", "Alim. domicílio"), ("ind", "Industriais"), ("serv", "Serviços"), ("adm", "Administrados"), ("livres", "Livres")]),
                                       ("demanda_oferta", "Demanda e oferta (crescimento da média anual, %)",
                                        [("consumo", "Consumo"), ("governo", "Governo"), ("fbcf", "Investimento"), ("exportacoes", "Exportações"),
                                         ("importacoes", "Importações"), ("agro", "Agro"), ("industria", "Indústria"), ("servicos", "Serviços")]),
                                       ("contas_fiscais", "Contas fiscais (4º trimestre, 12 meses, % do PIB; + = superávit)",
                                        [("primario", "Primário"), ("meta_gc", "Meta do gov. central"), ("juros", "Juros nominais"),
                                         ("nominal", "Resultado nominal"), ("divida", "Dívida bruta"), ("primario_rs", "Primário (R$ bi)"),
                                         ("receita_rs", "Arrecadação federal (R$ bi)"), ("receita_pib", "Arrecadação federal (% do PIB)"),
                                         ("liquida_rs", "Receita líquida do gov. central (R$ bi)"), ("liquida_pib", "Receita líquida (% do PIB)")]),
                                       ("juros_mercado", "Juros de mercado (fim do ano, % a.a.)",
                                        [("pre_1a", "Prefixado 1 ano"), ("pre_2a", "Prefixado 2 anos"), ("pre_5a", "Prefixado 5 anos")]),
                                       ("contas_externas", "Contas externas (4 trimestres até o 4º, % do PIB)",
                                        [("bc", "Balança de bens"), ("tc", "Transações correntes"), ("idp", "Investimento direto"),
                                         ("nfe", "Necessidade de financiamento"), ("tc_usd", "Transações correntes (US$ bi)")]),
                                       ("energia", "Energia (crescimento anual, %; preços em dezembro sobre dezembro)",
                                        [("diesel", "Diesel"), ("otto", "Ciclo Otto"), ("carga", "Carga de energia"),
                                         ("gasolina_ipca", "Gasolina no IPCA"), ("diesel_ipca", "Diesel no IPCA")])]:
            mc = {l["ano"]: l for l in (jc.get(chave) or {}).get("anual", [])}
            if not mc:
                continue
            L.append(f"**{titulo}**")
            L.append("| | " + " | ".join(r for _, r in colunas) + " |")
            L.append("|---" * (1 + len(colunas)) + "|")
            for a in anos:
                if a in mc:
                    L.append(f"| {a} | " + " | ".join(n(mc[a].get(k), 2 if k == "meta_gc" else 1) for k, _ in colunas) + " |")
        L.append("*Grupos do IPCA: divisão do núcleo e do não-núcleo da casa, com as diferenças entre grupos voltando à média "
                 "histórica. Demanda e oferta: elasticidades ao PIB, ao câmbio real e ao hiato dos EUA; os componentes não somam o PIB. "
                 "Contas fiscais: primário e dívida do modelo; juros pela taxa implícita histórica em relação à Selic; arrecadação "
                 "federal e receita líquida pela elasticidade ao PIB nominal, sem efeito no primário. "
                 "Juros de mercado: Selic média projetada no prazo mais o prêmio de prazo do satélite de curva, voltando à média. "
                 "Contas externas: razões ao PIB em dólares paradas, com o câmbio e o PIB nominal da projeção.*")

    # Cenários para clientes (blocos/cenarios.toml)
    cen = res.get("cenarios") or {}
    if cen:
        sec("Cenários para clientes")
        for c in cen.values():
            L.append(f"**{c['nome']}**: {c['descricao']}")
            L.append("| | Unidade | " + " | ".join(str(a) for a in c["anos"]) + " |")
            L.append("|---" * (2 + len(c["anos"])) + "|")
            for l in c["linhas"]:
                L.append(f"| {l['rotulo']} | {l['unidade']} | " + " | ".join(n(v, l["decimais"]) for v in l["valores"]) + " |")
            L.append("")
        L.append("*Tabelas montadas da projeção da casa e dos blocos a jusante, no formato de cada cliente (`blocos/cenarios.toml`). "
                 "Crescimento em média anual; IPCA e grupos em dezembro sobre dezembro; Selic e câmbio nas definições de mercado.*")

    # 2. Nota
    sec("Leitura do analista")
    L.append(res.get("nota") or "Sem nota registrada nesta rodada.")

    # 3. Julgamento
    sec("Julgamento: tunes aplicados")
    if res["tunes"]:
        L.append("| Variável | Trimestre | Casa | Base | Diferença | Motivo |")
        L.append("|---|---|---|---|---|---|")
        proj = est["trimestres_proj"]
        for t in res["tunes"]:
            i = proj.index(t["trimestre"]) if t["trimestre"] in proj else None
            bv = est["base"].get(t["var"], [None] * len(proj))[i] if i is not None else None
            d = 3 if t["var"] == "S" else 1
            rot = M.TUNAVEIS.get(t["var"], {}).get("rotulo", t["var"])
            L.append(f"| {rot} | {t['trimestre']}{' (antecipado)' if t.get('antecipado') else ''} | {n(float(t['valor']), d)} | {n(bv, d)} | "
                     f"{s(float(t['valor']) - bv, d) if bv is not None else '–'} | {t.get('motivo') or ''} |")
        L.append(f"*Fonte: rodada {res['rodada']}; base do modelo da vintage {res['base_vintage']}.*")
    else:
        L.append("Sem tunes: a projeção da casa é a base do modelo.")

    # 4. Ponto de partida
    sec(f"Ponto de partida ({T})")
    pp = [("Hiato do produto (%)", "L_GDP_GAP", 1), ("IPCA 12 meses (%)", "D4L_CPI", 1),
          ("Núcleo, 12 meses (%)", "D4L_CPIX", 1), ("Meta percebida (%)", "D4L_CPI_TAR", 1),
          ("Selic (%)", "RS", 1), ("Juro real ex ante (%)", "RR", 1), ("Juro real neutro (%)", "RR_BAR", 1),
          ("Hiato do câmbio real (%)", "L_Z_GAP", 1), ("Crescimento potencial (%)", "DLA_GDP_BAR", 1)]
    L.append("| Indicador | Valor |")
    L.append("|---|---|")
    for rot, v, d in pp:
        if v in h:
            L.append(f"| {rot} | {n(h[v][-1], d)} |")
    L.append(f"*Fonte: QPM do FPAS, filtro de Kalman sobre dados públicos (BCB, IBGE, FRED, Focus), vintage {res['base_vintage']}.*")

    # 5. Trajetória trimestral
    sec("Trajetória trimestral da casa")
    tr = res["trimestres_proj"][:8]
    p = res["projecao"]
    vs = [("IPCA 12 meses (%)", "D4L_CPI", 1), ("Núcleo, 12 meses (%)", "D4L_CPIX", 1),
          ("PIB tri anualizado (%)", "DLA_GDP", 1), ("Hiato (%)", "L_GDP_GAP", 1),
          ("Selic (%)", "RS", 1), ("Câmbio (R$/US$)", "S", 2)]
    L.append("| | " + " | ".join(tr) + " |")
    L.append("|---" * (1 + len(tr)) + "|")
    for rot, v, d in vs:
        if v in p:
            L.append(f"| {rot} | " + " | ".join(n(x, d) for x in p[v][:8]) + " |")
    L.append(f"*Fonte: QPM do FPAS, rodada {res['rodada']}.*")

    # 6. Método e ressalvas
    sec("Método e ressalvas")
    L.append("- QPM de economia aberta calibrado para o Brasil, com inflação em núcleo e não-núcleo, meta percebida pelo Focus "
             "de longo prazo e bloco externo dos EUA. Só dados públicos.")
    L.append("- Tunes exatos, não antecipados pelos agentes: cada um fixa a variável no trimestre com o choque da própria equação.")
    L.append("- Parâmetros calibrados e revistos por testes fora da amostra (ver `analises/` e CHANGELOG), não estimados.")
    L.append("- A avaliação ex post desta rodada aparece no painel quando saírem os dados dos trimestres projetados.")

    L.append("## Fontes")
    for k, v in est.get("fontes", {}).items():
        L.append(f"- {k}: {v}")
    if fdata:
        L.append(f"- Focus/BCB, expectativas anuais (IPCA, PIB Total, Selic, Câmbio), medianas de {fdata}.")
    # Linhas de tabela consecutivas ficam juntas; o resto, separado por linha em branco
    blocos, atual = [], []
    for x in L:
        if x.startswith("|"):
            atual.append(x)
            continue
        if atual:
            blocos.append("\n".join(atual)); atual = []
        blocos.append(x)
    if atual:
        blocos.append("\n".join(atual))
    return "\n\n".join(blocos) + "\n"


HTML = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<style>
body {{ font-family: "Inter", system-ui, sans-serif; color: #1d2329; max-width: 980px; margin: 32px auto; padding: 0 20px; font-size: 14px; line-height: 1.5; }}
p:first-child {{ letter-spacing: .08em; font-size: 12px; color: #6b7378; }}
h1 {{ font-size: 24px; margin: 4px 0 6px; }} h2 {{ font-size: 16px; margin-top: 28px; border-bottom: 1px solid #e2e0d8; padding-bottom: 4px; }}
blockquote {{ margin: 16px 0; padding: 10px 14px; background: #f6f5f1; border-left: 3px solid #2f6fa8; }}
table {{ border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; font-size: 13px; }}
th, td {{ padding: 5px 7px; border-bottom: 1px solid #e2e0d8; text-align: right; }} th:first-child, td:first-child {{ text-align: left; }}
table:has(th:nth-child(6):last-child) td:last-child {{ text-align: left; }} em {{ color: #6b7378; font-size: 12px; }}
@media print {{ body {{ margin: 0; }} }}
</style></head><body>
{corpo}
</body></html>
"""


def gerar(arq: Path, com_focus=True):
    """Gera o relatório da rodada ao lado do resultado.

    Grava ``<rodada>.relatorio.md``, ``<rodada>.relatorio.html`` e, se ainda
    não existir, ``<rodada>.focus.json`` com o Focus do momento.

    Parameters
    ----------
    arq : pathlib.Path
        Caminho do ``.resultado.json``.
    com_focus : bool, default True
        Buscar o Focus quando não houver ``.focus.json``.
    """
    res = json.loads(arq.read_text())
    est = json.loads((RAIZ / "vintages" / res["base_vintage"] / "estado.json").read_text())
    stem = arq.name.replace(".resultado.json", "")
    ff = arq.with_name(stem + ".focus.json")
    focus = None
    if ff.exists():
        focus = json.loads(ff.read_text())
    elif com_focus:
        T = res["ultimo_trimestre"]
        a0 = int(T[:4]) + (1 if T.endswith("Q4") else 0)
        try:
            focus = focus_anual([a0, a0 + 1, a0 + 2])
            ff.write_text(json.dumps(focus, ensure_ascii=False, indent=1))
        except Exception as e:  # noqa: BLE001
            print(f"Focus indisponível: {e}")
    md = montar(res, est, focus)
    arq.with_name(stem + ".relatorio.md").write_text(md)
    titulo = md.split("\n", 3)[2].lstrip("# ")
    corpo = markdown.markdown(md, extensions=["tables"])
    arq.with_name(stem + ".relatorio.html").write_text(HTML.format(titulo=titulo, corpo=corpo))
    print(f"relatório: {stem}.relatorio.md / .html")


def main():
    """Linha de comando: ``python -m qpm.relatorio <resultado> [--sem-focus]``."""
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivo")
    ap.add_argument("--sem-focus", action="store_true")
    a = ap.parse_args()
    gerar(Path(a.arquivo), not a.sem_focus)


if __name__ == "__main__":
    main()

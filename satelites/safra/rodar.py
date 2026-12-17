"""Satélite de safra e PIB agro do FPAS, no contrato comum dos satélites
(`fpas.satelite`).

Uso: ``python -m satelites.safra.rodar [--saida DIR] [--forcar]``

Não sugere tunes: a agropecuária projetada alimenta o bloco a jusante de
demanda e oferta (`blocos.demanda_oferta`) pela última edição.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import safra_modelo as sm

PASTA_SAT = Path(__file__).resolve().parent


def _br(v, d=1, sinal=False):
    t = f"{v:+.{d}f}" if sinal else f"{v:.{d}f}"
    return t.replace(".", ",").replace("-", "−")


def calcular(D):
    """Histórico, ponte, avaliação e projeção.

    Parameters
    ----------
    D : dict
        Saída de `safra_modelo.coleta`.

    Returns
    -------
    dict
        ``H`` (`safra_modelo.historico`), ``aval`` (`safra_modelo.avaliar`) e
        ``proj`` (`safra_modelo.projetar`).
    """
    H = sm.historico(D["lspa"], D["pam"], D["va"])
    return {"H": H, "aval": sm.avaliar(D["lspa"], D["pam"], D["va"], H),
            "proj": sm.projetar(D["lspa"], D["pam"], H, D["nominal"], D["va"])}


def editar(R, D, ficha):
    """Monta a edição.

    Parameters
    ----------
    R : dict
        Saída de `calcular`.
    D : dict
        Coleta.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    p, H, av = R["proj"], R["H"], R["aval"]
    ano, mes = p["ano"], p["mes"]
    qs = [f"{ano}Q{t + 1}" for t in range(4)]
    lin = [[q, p["lavouras"][t], p["modelo"][t], p["va"][t] if p["divulgado"][t] else None,
            "divulgado" if p["divulgado"][t] else "satélite", p["contribuicao"][t]] for t, q in enumerate(qs)]
    tab_q = fs.tabela(f"Agropecuária em {ano}", ["Trimestre", "Lavouras (%)", "Satélite (%)", "Realizado (%)", "Usado", "Contribuição ao PIB (p.p.)"],
                      lin, f"Variação sobre o mesmo trimestre de {ano - 1}. Lavouras pelo LSPA de {mes} com o calendário de colheita; "
                      "satélite pela ponte com o valor adicionado. Contribuição: peso da agropecuária no PIB nominal do mesmo "
                      "trimestre do ano anterior vezes a variação usada.", 2, "trimestral")
    lc = [[sm.ROTULOS[c["lavoura"]], c["peso"], c["anterior"] / 1e3, c["estimada"] / 1e3, c["variacao"]] for c in p["culturas"]]
    tab_c = fs.tabela("Lavouras no LSPA", ["Lavoura", "Peso (%)", f"Produção {ano - 1} (mil t)", f"Estimativa de {mes} (mil t)", "Variação (%)"],
                      lc, f"Peso: valor da produção de {ano - 1} (ou do último ano da PAM). Produção do ano anterior pela estimativa de dezembro.",
                      1, "lavouras")
    pt = p["ponte"]
    tab_p = fs.tabela("Ponte das lavouras para o valor adicionado", ["Termo", "Valor"],
                      [["Constante (p.p.)", pt["a"]], ["Lavouras", pt["b"]], ["R²", pt["r2"]], ["Desvio do resíduo (p.p.)", pt["dp"]],
                       ["Trimestres", pt["n"]]], f"MQO trimestral de {sm.INICIO_PONTE} a {ano - 1}.", 3, "ponte")
    aval = [[f"mês {m}", s, r, pv, n] for m, s, r, pv, n in av["tabela"]]
    ok = all(s < r for _, s, r, _, _ in av["tabela"])
    avaliacao = fav.resumo(ficha["criterio"], "passa" if ok else "nao_passa", aval,
                           ["Informação do LSPA", "RMSE satélite", "RMSE média", "p (DM)", "Erros"], "p.p.",
                           f"Anos de {av['anos'][0]} a {av['anos'][1]}, os quatro trimestres de cada ano com a estimativa do LSPA do mês "
                           "de referência indicado (divulgada no mês seguinte), mesmo os trimestres que já tinham saído. Na média do ano, "
                           f"o RMSE vai de {_br(av['anual'][0][1])} p.p. com o LSPA de janeiro a {_br(av['anual'][-1][1])} p.p. com o de "
                           f"dezembro, contra {_br(av['anual'][0][2])} p.p. da média histórica.")
    h = H.loc[H.index >= H.index.max() - 31]
    fit = pt["a"] + pt["b"] * h["lavouras"]
    g = fs.grafico("Agropecuária: valor adicionado e lavouras", [str(q) for q in h.index], [
        {"nome": "valor adicionado", "valores": [None if not np.isfinite(v) else round(float(v), 2) for v in h["va"]]},
        {"nome": "pela safra (ponte)", "valores": [round(float(v), 2) for v in fit], "estilo": "tracejado", "cor": "#3c8d5a"},
    ], "% sobre o mesmo trimestre do ano anterior", "Lavouras pela estimativa final (dezembro) de cada ano.", chave="historico")
    pend = [q for q, d in zip(qs, p["divulgado"]) if not d]
    resumo = [f"Agropecuária de {_br(p['anual'], 1, True)}% em {ano} com o LSPA de {mes}; contribuição de "
              f"{_br(float(np.mean(p['contribuicao'])), 2, True)} p.p. ao PIB na média do ano",
              f"Soja {_br(next(c['variacao'] for c in p['culturas'] if c['lavoura'] == 'soja'), 1, True)}% sobre {ano - 1}; "
              f"lavouras do LSPA {_br(float(np.mean(p['lavouras'])), 1, True)}% na média dos trimestres"]
    if pend:
        resumo.append("Satélite em " + ", ".join(f"{q} ({_br(p['modelo'][qs.index(q)], 1, True)}%)" for q in pend))
    chave = {"lspa": mes, "va": str(D["va"].index.max())}
    return fs.edicao(ficha, mes, "independente", chave, resumo, [tab_q, tab_c, tab_p], [g], avaliacao, [],
                     fdados.informacao({"va_agropecuaria": D["va"].to_timestamp(), "lspa_soja": D["lspa"]["soja"].to_timestamp(),
                                        "lspa_cana": D["lspa"]["cana"].to_timestamp()}), {k: str(v) for k, v in D["fontes"].items()}, [],
                     {"ano": ano, "trimestres": qs, "va": [round(v, 3) for v in p["va"]], "modelo": [round(v, 3) for v in p["modelo"]],
                      "divulgado": p["divulgado"], "contribuicao": [round(float(v), 4) for v in p["contribuicao"]],
                      "anual": round(p["anual"], 3), "ponte": {k: round(v, 4) for k, v in pt.items()}, "avaliacao": av},
                     origem=f"LSPA de {mes}")


def main(argv=None):
    """Roda o satélite de safra e grava a edição.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando (`fpas.satelite.argumentos`).

    Returns
    -------
    int
        Código de saída.
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    a = fs.argumentos(ficha["nome"], ficha).parse_args(argv)
    D = sm.coleta()
    fs.gravar(PASTA_SAT, editar(calcular(D), D, ficha), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

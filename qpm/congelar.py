"""Congela a projeção da casa a partir de um arquivo de tunes.

Uso: ``python -m qpm.congelar rodadas/2026-12-15-gabriel.json``

O arquivo de tunes (gerado pela interface) tem o formato:
{
  "rodada": "2026-12",
  "base_vintage": "2026-12-13",
  "autor": "Gabriel",
  "nota": "texto livre",
  "tunes": [{"var": "RS", "trimestre": "2026Q4", "valor": 15.0, "motivo": "Copom"}]
}
A projeção é refeita com a solução e o estado gravados na vintage de base, para
que o resultado não mude quando os dados forem atualizados depois.
O resultado vai para rodadas/<nome>.resultado.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import motor, rodada

RAIZ = Path(__file__).resolve().parent.parent


def solucao_da_vintage(estado):
    """Reconstrói a solução gravada numa vintage.

    Parameters
    ----------
    estado : dict
        ``estado.json`` da vintage.

    Returns
    -------
    m : types.SimpleNamespace
        Variáveis, choques e ``idx`` (mesma interface de `motor.Modelo`), mais
        os tunáveis e as unidades da vintage.
    sol : types.SimpleNamespace
        ``c``, ``P``, ``Q`` e ``J`` (``None`` em vintages anteriores à 1.7.0)
        da vintage (mesma interface de `motor.Solucao`), mais ``borda`` e
        ``cov_borda``: choques (k × m) e covariâncias (k × n × n) da borda
        irregular, ``None`` em vintages sem borda (ADR 0043).
    x0 : numpy.ndarray
        Estado no último trimestre do histórico, nas unidades do modelo.
    """
    s = estado["solucao"]
    m = SimpleNamespace(variaveis=estado["variaveis"], choques=estado["choques"],
                        idx=lambda v: estado["variaveis"].index(v), tunaveis=estado["tunaveis"],
                        taxas_log=estado["taxas_log"], niveis_log=estado.get("niveis_log") or ["L_S"])
    sol = SimpleNamespace(modelo=m, c=np.array(s["c"]), P=np.array(s["P"]), Q=np.array(s["Q"]),
                          J=np.array(s["J"]) if "J" in s else None,
                          borda=np.array(s["borda"], float) if s.get("borda") else None,
                          cov_borda=np.array(s["cov_borda"], float) if s.get("cov_borda") else None)
    return m, sol, np.array(s["x0"])


def validar(estado, rod):
    """Confere os tunes de uma rodada, pelas variáveis da vintage de base.

    Parameters
    ----------
    estado : dict
        ``estado.json`` da vintage de base.
    rod : dict
        Arquivo da rodada (``rodadas/<nome>.json``).

    Returns
    -------
    list of str
        Mensagens de erro: variável não tunável, trimestre fora do horizonte,
        valor inválido, dois tunes com o mesmo choque no mesmo trimestre ou
        tune antecipado numa vintage sem a matriz J.
        Vazia se a rodada estiver correta.
    """
    erros = []
    proj = estado["trimestres_proj"]
    tunaveis, niveis = estado["tunaveis"], estado.get("niveis_log") or ["L_S"]
    vistos = {}
    for i, t in enumerate(rod.get("tunes", [])):
        if t.get("var") not in tunaveis:
            erros.append(f"tune {i + 1}: variável {t.get('var')!r} não é tunável na vintage {estado.get('vintage')}")
            continue
        if t.get("trimestre") not in proj:
            erros.append(f"tune {i + 1}: trimestre {t.get('trimestre')!r} fora do horizonte {proj[0]}–{proj[-1]}")
            continue
        try:
            v = float(t["valor"])
            if not np.isfinite(v) or ((t["var"] == "S" or t["var"] in niveis) and v <= 0):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            erros.append(f"tune {i + 1}: valor inválido")
            continue
        if t.get("antecipado") and "J" not in estado["solucao"]:
            erros.append(f"tune {i + 1}: a vintage {estado.get('vintage')} não aceita tunes antecipados (anterior à 1.7.0)")
            continue
        ch = (t["trimestre"], tunaveis[t["var"]]["choque"])
        if ch in vistos:
            erros.append(f"tune {i + 1}: {t['var']} e {vistos[ch]} em {t['trimestre']} usam o mesmo choque")
        vistos[ch] = t["var"]
    return erros


def _passos(tunes, proj):
    """Tunes com o passo (1 a h) no lugar do trimestre, para `motor.projetar`."""
    return [{"var": t["var"], "passo": proj.index(t["trimestre"]) + 1, "valor": t["valor"],
             "antecipado": bool(t.get("antecipado"))} for t in tunes]


def calcular(estado, tunes):
    """Projeção da casa com tunes, nas unidades exibidas.

    Mesma conta de ``site/motor.js``; o teste de paridade garante que as duas
    dão o mesmo resultado.

    Parameters
    ----------
    estado : dict
        ``estado.json`` da vintage de base.
    tunes : list of dict
        Tunes com ``var``, ``trimestre``, ``valor`` (unidade exibida) e,
        opcionalmente, ``antecipado``.

    Returns
    -------
    series : dict of list
        Projeção trimestral de cada série exibida.
    anual : list of dict
        Tabela anual (histórico e projeção), como em `rodada.tabela_anual`.
    choques : dict of list
        Choques usados por trimestre, só os não nulos, nas unidades dos choques.
    """
    m, sol, x0 = solucao_da_vintage(estado)
    proj = estado["trimestres_proj"]
    X, E = motor.projetar(sol, x0, len(proj), _passos(tunes, proj), borda=sol.borda)
    series = rodada.series_exibidas(m, X)
    h = estado["hist"]
    anual = rodada.tabela_anual(estado["trimestres_hist"] + proj,
                                {k: h[k] + series[k] for k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]}, estado.get("pib_ibge"))
    choques = {estado["choques"][j]: rodada._r(E[:, j]) for j in range(E.shape[1]) if np.any(E[:, j] != 0)}
    return series, anual, choques


def anual_mercado(estado, series):
    """Tabela anual da projeção nas definições do Focus (`blocos.mercado`).

    Parameters
    ----------
    estado : dict
        ``estado.json`` da vintage de base.
    series : dict of list
        Projeção trimestral na unidade exibida (saída de `calcular`).

    Returns
    -------
    list of dict
        IPCA dezembro sobre dezembro, Selic meta no fim do ano, câmbio média
        de dezembro e médias anuais, por ano (histórico e projeção).
    """
    from blocos.mercado import anual_mercado as am
    h = estado["hist"]
    return am(estado["trimestres_hist"] + estado["trimestres_proj"],
              {k: h[k] + series[k] for k in ["D4L_CPI", "RS", "S"]}, (estado.get("mercado_conhecido") or {}).get("anos"))


def historia(estado, tunes):
    """Leque de incerteza e decomposição por choques da projeção da casa.

    Mesma conta de ``site/motor.js`` (``leque`` e ``decompor``).

    Parameters
    ----------
    estado : dict
        ``estado.json`` da vintage de base.
    tunes : list of dict
        Tunes com ``var``, ``trimestre`` e ``valor`` (unidade exibida).

    Returns
    -------
    dict
        ``leque`` (bandas trimestrais na unidade exibida e desvios-padrão das
        contas anuais, `qpm.leque`) e ``decomposicao`` (condições iniciais,
        contribuições por grupo de choques e a parte dos tunes, nas unidades do
        modelo, `qpm.decomposicao`); com tunes, ``origens`` (o efeito dos de
        cada satélite, `qpm.decomposicao.por_origem`). Vazio para vintages anteriores à 1.3.0,
        que não gravam a covariância do estado.
    """
    from . import decomposicao, leque
    out = {}
    m, sol, x0 = solucao_da_vintage(estado)
    proj = estado["trimestres_proj"]
    X, E, EA = motor.projetar(sol, x0, len(proj), _passos(tunes, proj), separar=True, borda=sol.borda)
    if "P0" in estado["solucao"]:
        series = rodada.series_exibidas(m, X)
        h = estado["hist"]
        comb = {k: h[k] + series[k] for k in ["DLA_GDP", "D4L_CPI", "RS", "S", "L_GDP_GAP"]}
        out["leque"] = leque.leque(sol, np.array(estado["solucao"]["P0"]), X, estado["trimestres_hist"], proj,
                                   comb, list(estado["rotulos"]), estado.get("desvios_choques"), inicio=sol.cov_borda)
    if "decomposicao" in estado:
        out["decomposicao"] = decomposicao.projecao(sol, estado["decomposicao"], E, EA=EA, borda=sol.borda)
    if tunes:
        out["origens"] = decomposicao.por_origem(sol, tunes, proj, E, EA)
    return out


def jusante(estado, series, anual):
    """Blocos a jusante sobre a projeção da casa (`blocos.jusante`).

    Parameters
    ----------
    estado : dict
        ``estado.json`` da vintage de base.
    series : dict of list
        Projeção trimestral da casa na unidade exibida (saída de `calcular`).
    anual : list of dict
        Tabela anual da casa (saída de `calcular`).

    Returns
    -------
    dict
        ``{"jusante": {...}}`` com PIB nominal e desemprego da casa, ou vazio
        para vintages sem os insumos (anteriores à 1.4.0).
    """
    ins = estado.get("jusante_insumos")
    if not ins:
        return {}
    from blocos import jusante as J
    return {"jusante": J.calcular(ins, estado["trimestres_hist"], estado["trimestres_proj"], estado["hist"], series, anual)}


def pendentes(pasta=None):
    """Rodadas enviadas que ainda não têm resultado.

    Parameters
    ----------
    pasta : pathlib.Path, optional
        Pasta das rodadas. Padrão: ``rodadas/``.

    Returns
    -------
    list of pathlib.Path
        Arquivos de tunes sem ``.resultado.json``, em ordem de nome.
    """
    pasta = Path(pasta) if pasta else RAIZ / "rodadas"
    return [f for f in sorted(pasta.glob("*.json")) if not f.name.endswith((".resultado.json", ".focus.json"))
            and not f.with_name(f.stem + ".resultado.json").exists()]


def main(argv=None):
    """Congela uma rodada: grava ``rodadas/<nome>.resultado.json``.

    Um resultado já gravado não é refeito: é o registro da avaliação ex post.
    Para conferir uma mudança, use ``--saida`` com outra pasta.

    Parameters
    ----------
    argv : list of str, optional
        Caminho do arquivo da rodada e, opcionalmente, ``--saida <pasta>``; ou
        ``--pendentes``, para só listar as que ainda não têm resultado
        (`pendentes`).

    Returns
    -------
    int
        0 em caso de sucesso; 1 se a rodada já tiver resultado, a vintage de
        base não existir ou os tunes forem inválidos.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivo", nargs="?")
    ap.add_argument("--saida", help="gravar em outra pasta, sem tocar no resultado congelado")
    ap.add_argument("--pendentes", action="store_true", help="só listar as rodadas sem resultado")
    a = ap.parse_args(argv)
    if a.pendentes:
        for f in pendentes():
            print(f.relative_to(RAIZ).as_posix())
        return 0
    if not a.arquivo:
        ap.error("informe o arquivo da rodada")
    arq = Path(a.arquivo)
    saida = (Path(a.saida) if a.saida else arq.parent) / (arq.stem + ".resultado.json")
    if not a.saida and saida.exists():
        print(f"{saida} já existe e não é refeito; para corrigir, congele uma rodada nova", file=sys.stderr)
        return 1
    rod = json.loads(arq.read_text())
    vint = RAIZ / "vintages" / rod["base_vintage"] / "estado.json"
    if not vint.exists():
        print(f"vintage {rod['base_vintage']} não encontrada", file=sys.stderr)
        return 1
    estado = json.loads(vint.read_text())
    erros = validar(estado, rod)
    if erros:
        print("\n".join(erros), file=sys.stderr)
        return 1
    series, anual, choques = calcular(estado, rod.get("tunes", []))
    res = {
        "arquivo": arq.name,
        "rodada": rod.get("rodada"),
        "autor": rod.get("autor"),
        "nota": rod.get("nota", ""),
        "base_vintage": rod["base_vintage"],
        "ultimo_trimestre": estado["ultimo_trimestre"],
        "congelado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "tunes": rod.get("tunes", []),
        "trimestres_proj": estado["trimestres_proj"],
        "projecao": series,
        "anual": anual,
        "anual_mercado": anual_mercado(estado, series),
        **({"mercado_conhecido": estado["mercado_conhecido"]} if estado.get("mercado_conhecido") else {}),
        "choques_usados": choques,
        **historia(estado, rod.get("tunes", [])),
        **jusante(estado, series, anual),
    }
    if res.get("jusante"):
        from blocos import cenarios
        a0 = int(estado["trimestres_proj"][0][:4])
        anos = sorted({int(l["ano"]) for l in res["anual_mercado"] if int(l["ano"]) >= a0})
        res["cenarios"] = cenarios.montar(anual, res["anual_mercado"], res["jusante"], anos)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(f"projeção da casa congelada em {saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

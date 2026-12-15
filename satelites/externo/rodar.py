"""Satélite de premissas externas (EUA) do FPAS.

Trajetórias trimestrais para o bloco externo do QPM a partir de fontes
públicas, como sugestões de tune (nada entra sozinho):

- Fed funds (RS_RW): mediana do FOMC (Summary of Economic Projections) para o
  fim de cada ano e para o longo prazo, interpolada linearmente a partir da
  última média trimestral do fed funds efetivo.
- Inflação (DLA_CPI_RW, CPI tri anualizado): mediana do FOMC para a inflação
  PCE (4º tri/4º tri) de cada ano, mais a diferença média CPI − PCE dos
  últimos 10 anos (o QPM usa o CPI).
- Hiato (L_GDP_RW_GAP): parte do último hiato observado (PIB real / PIB
  potencial do CBO) e acumula a diferença entre o crescimento da mediana do
  FOMC e o crescimento potencial projetado pelo CBO.
Depois do horizonte do FOMC (ano + 2), as medianas de longo prazo.

Uso: ``python -m satelites.externo.rodar [--forcar]``
Precisa de FRED_API_KEY. Grava satelites/externo/saida/ultima.json quando as
trajetórias mudam (nova reunião com projeções ou novo dado), salvo --forcar.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd

from qpm import dados

PASTA = Path(__file__).resolve().parent / "saida"
HORIZONTE = 12  # trimestres
SEP = {"fed": "FEDTARMD", "fed_lp": "FEDTARMDLR", "pce": "PCECTPIMD", "pce_lp": "PCECTPIMDLR",
       "pib": "GDPC1MD", "pib_lp": "GDPC1MDLR"}
HIST = {"pib": "GDPC1", "pot": "GDPPOT", "cpi": "CPIAUCSL", "pcepi": "PCEPI", "ff": "FEDFUNDS"}


def serie(cod):
    """Série do FRED com cópia local em ``dados/cache/fred_<código>.csv``.

    Parameters
    ----------
    cod : str
        Código no FRED.

    Returns
    -------
    serie : pandas.Series
        Série na unidade e frequência do FRED.
    fonte : str
        Descrição da fonte efetiva (API ou cópia local).
    """
    f = dados.CACHE / f"fred_{cod}.csv"
    try:
        s = dados.fred(cod)
        dados.CACHE.mkdir(parents=True, exist_ok=True)
        s.rename("valor").to_csv(f, index_label="data")
        return s, f"FRED {cod}"
    except Exception as e:  # noqa: BLE001
        if not f.exists():
            raise
        s = pd.read_csv(f, parse_dates=["data"]).set_index("data")["valor"]
        return s, f"FRED {cod}, cópia local (download falhou: {e})"


def atualizado_em(cod):
    """Data da última atualização de uma série no FRED.

    Parameters
    ----------
    cod : str
        Código no FRED.

    Returns
    -------
    str or None
        Data ``AAAA-MM-DD``; ``None`` sem ``FRED_API_KEY`` ou se a consulta
        falhar.
    """
    chave = os.environ.get("FRED_API_KEY")
    if not chave:
        return None
    try:
        q = urllib.parse.urlencode({"series_id": cod, "api_key": chave, "file_type": "json"})
        return json.loads(dados._get(f"https://api.stlouisfed.org/fred/series?{q}", timeout=60))["seriess"][0]["last_updated"][:10]
    except Exception:  # noqa: BLE001
        return None


def por_ano(s):
    """Série anual em dicionário por ano.

    Parameters
    ----------
    s : pandas.Series
        Série com índice de datas (uma observação por ano).

    Returns
    -------
    dict of int to float
        Valor por ano.
    """
    return {int(d.year): float(v) for d, v in s.items()}


def trajetorias():
    """Trajetórias trimestrais do bloco externo para os próximos trimestres.

    - Fed funds (``RS_RW``, % a.a.): interpolação linear entre a última média
      trimestral efetiva, as medianas do FOMC para o 4º tri de cada ano e a
      mediana de longo prazo um ano depois do último ano.
    - CPI (``DLA_CPI_RW``, tri anualizado, %): inflação PCE do FOMC (4º tri/4º
      tri) mais a diferença média CPI − PCE dos últimos 10 anos; no ano
      corrente, o trimestre que falta fecha o ano dado o realizado.
    - Hiato (``L_GDP_RW_GAP``, %): parte do último hiato (PIB / potencial do
      CBO) e acumula a diferença entre o crescimento do FOMC e o potencial.

    Returns
    -------
    linhas : list of dict
        Um trimestre por linha (`HORIZONTE` + 2), com as três variáveis.
    meta : dict
        Medianas do FOMC por ano e de longo prazo, diferença CPI − PCE, último
        hiato e último fed funds.
    fontes : dict
        Fonte efetiva de cada série.
    """
    fontes = {}
    H = {}
    for k, c in HIST.items():
        H[k], fontes[c] = serie(c)
    S = {}
    for k, c in SEP.items():
        try:
            S[k], fontes[c] = serie(c)
        except Exception as e:  # noqa: BLE001
            fontes[c] = f"FRED {c} indisponível: {e}"
    for k in ["fed", "pce", "pib"]:
        if k not in S:
            raise RuntimeError(f"mediana do FOMC indisponível: {SEP[k]}")

    # Histórico trimestral
    q = lambda s: s.groupby(s.index.to_period("Q")).mean()
    pib = H["pib"].copy(); pib.index = pib.index.to_period("Q")
    pot = H["pot"].copy(); pot.index = pot.index.to_period("Q")
    gap = (100 * np.log(pib / pot.reindex(pib.index))).dropna()
    ff = q(H["ff"])
    ff = ff[H["ff"].groupby(H["ff"].index.to_period("Q")).count() == 3]
    cpi_y = (H["cpi"] / H["cpi"].shift(12) - 1) * 100
    pce_y = (H["pcepi"] / H["pcepi"].shift(12) - 1) * 100
    cunha = float((cpi_y - pce_y).dropna().iloc[-120:].mean())

    fed, pce, cres = por_ano(S["fed"]), por_ano(S["pce"]), por_ano(S["pib"])
    fed_lp = float(S["fed_lp"].iloc[-1]) if "fed_lp" in S else fed[max(fed)]
    pce_lp = float(S["pce_lp"].iloc[-1]) if "pce_lp" in S else 2.0
    cres_lp = float(S["pib_lp"].iloc[-1]) if "pib_lp" in S else cres[max(cres)]
    ano_max = max(fed)

    t0_gap, t0_ff = gap.index[-1], ff.index[-1]
    inicio = min(t0_gap, t0_ff) + 1
    quarters = pd.period_range(inicio, periods=HORIZONTE + 2, freq="Q")

    # Fed funds: âncoras no 4º tri de cada ano e longo prazo um ano depois do último
    ancoras = {t0_ff: float(ff.iloc[-1])}
    for a, v in fed.items():
        qa = pd.Period(f"{a}Q4", freq="Q")
        if qa > t0_ff:
            ancoras[qa] = v
    ancoras[pd.Period(f"{ano_max + 1}Q4", freq="Q")] = fed_lp
    xs = np.array([p.ordinal for p in sorted(ancoras)])
    ys = np.array([ancoras[p] for p in sorted(ancoras)])
    ff_path = {p: float(np.interp(p.ordinal, xs, ys)) for p in quarters}

    # Inflação e crescimento: o ano (4º tri/4º tri) do FOMC vale para cada
    # trimestre do ano; no ano corrente, o trimestre que falta é o que fecha o
    # ano dado o que já foi realizado.
    pce_q = q(H["pcepi"])
    pce_q = pce_q[H["pcepi"].groupby(H["pcepi"].index.to_period("Q")).count() == 3]
    pce_a = ((pce_q / pce_q.shift(1)) ** 4 - 1) * 100
    pib_a = ((pib / pib.shift(1)) ** 4 - 1) * 100

    def fecha_ano(valor_ano, realizado, p):
        feitos = [realizado.get(pd.Period(f"{p.year}Q{k}", freq="Q")) for k in range(1, 5)]
        if any(v is None or not np.isfinite(v) for v in feitos[: p.quarter - 1]):
            return valor_ano
        faltam = 4 - (p.quarter - 1)
        f_feito = np.prod([(1 + v / 100) ** 0.25 for v in feitos[: p.quarter - 1]]) if p.quarter > 1 else 1.0
        return float((((1 + valor_ano / 100) / f_feito) ** (4 / faltam) - 1) * 100)

    def anual(d, lp, p, realizado=None):
        v = d.get(p.year, lp)
        if realizado is not None and p.year in d:
            return fecha_ano(v, realizado, p)
        return v

    pot_g = (pot / pot.shift(1)) ** 4 * 100 - 100
    g = gap.iloc[-1]
    gap_path = {}
    for p in pd.period_range(t0_gap + 1, quarters[-1], freq="Q"):
        gpot = float(pot_g.get(p, pot_g.dropna().iloc[-1]))
        g = g + (anual(cres, cres_lp, p, pib_a) - gpot) / 4
        gap_path[p] = g

    linhas = []
    for p in quarters:
        linhas.append({
            "trimestre": str(p),
            "RS_RW": round(ff_path[p], 3) if p > t0_ff else None,
            "DLA_CPI_RW": round(anual(pce, pce_lp, p, pce_a) + cunha, 3) if p > pce_q.index[-1] else None,
            "L_GDP_RW_GAP": round(float(gap_path[p]), 3) if p in gap_path else None,
        })
    meta = {"cunha_cpi_pce": round(cunha, 2), "fed_sep": fed, "fed_lp": fed_lp, "pce_sep": pce, "pce_lp": pce_lp,
            "pib_sep": cres, "pib_lp": cres_lp, "ultimo_hiato": {"trimestre": str(t0_gap), "valor": round(float(gap.iloc[-1]), 2)},
            "ultimo_fed": {"trimestre": str(t0_ff), "valor": round(float(ff.iloc[-1]), 2)}}
    return linhas, meta, fontes


def main(argv=None):
    """Roda o satélite externo e grava ``satelites/externo/saida``.

    Grava só quando as sugestões mudam (nova reunião com projeções ou dado
    novo), salvo com ``--forcar``. É premissa oficial: não tem avaliação fora
    da amostra.

    Parameters
    ----------
    argv : list of str, optional
        ``--forcar``.

    Returns
    -------
    int
        Código de saída.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--forcar", action="store_true")
    a = ap.parse_args(argv)

    linhas, meta, fontes = trajetorias()
    sep_data = atualizado_em(SEP["fed"])
    rot = {"RS_RW": "Fed funds", "DLA_CPI_RW": "CPI", "L_GDP_RW_GAP": "hiato"}
    sugestoes = [{"var": v, "trimestre": l["trimestre"], "valor": l[v],
                  "fonte": f"premissas EUA (FOMC{' ' + sep_data if sep_data else ''}, CBO)",
                  "meses": rot[v]}
                 for l in linhas for v in rot if l[v] is not None]

    ultima = PASTA / "ultima.json"
    if ultima.exists() and not a.forcar:
        antes = json.loads(ultima.read_text())
        if antes.get("sugestoes") == sugestoes:
            print("premissas externas sem mudança; nada a gravar")
            return 0

    out = {
        "modelo": "Premissas externas (EUA): medianas do FOMC e PIB potencial do CBO",
        "nome": "EUA",
        "origem": f"FOMC (SEP){', atualizado em ' + sep_data if sep_data else ''}",
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "trimestres": linhas,
        "metodo": meta,
        "fontes": fontes,
        "avaliacao": {"aprovado": True, "criterio": "premissa de fontes oficiais, sem avaliação fora da amostra"},
        "sugestoes": sugestoes,
    }
    PASTA.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(out, ensure_ascii=False, indent=1, default=str)
    ultima.write_text(texto)
    (PASTA / f"{dt.date.today().isoformat()}.json").write_text(texto)
    print(f"premissas externas: {len(sugestoes)} sugestões; Fed {meta['fed_sep']} (LP {meta['fed_lp']}), "
          f"PCE {meta['pce_sep']}, PIB {meta['pib_sep']}, cunha CPI−PCE {meta['cunha_cpi_pce']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

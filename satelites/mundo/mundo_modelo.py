"""Modelo do satélite de economia global além dos EUA.

Premissas oficiais e dados recentes de China e área do euro:

* **FMI (World Economic Outlook, API do DataMapper):** crescimento do PIB
  real e inflação média de China, área do euro, mundo e, para comparar,
  EUA, no ano corrente e nos dois seguintes;
* **FRED:** PIB real da área do euro (trimestral), inflação ao consumidor
  harmonizada (HICP, mensal) e taxa de depósito do BCE (diária);
* **OCDE (Key Economic Indicators):** PIB da China em 4 trimestres e, por mês,
  exportações, importações e preços ao consumidor em 12 meses. A produção
  industrial da China nessa base está corrompida e não é usada; um nowcast do
  PIB com as demais não bateu repetir o último valor (ADR 0074).

Não há modelo próprio: são premissas oficiais (ADR 0053). A API do FMI
recusa acessos vindos de servidores de nuvem; sem ela, valem a última cópia
local e, depois, as premissas digitadas em ``satelites/mundo/premissas.toml``.
"""
from __future__ import annotations

import io
import json
import tomllib
from pathlib import Path

import pandas as pd

from fpas import dados as fdados

URL_FMI = "https://www.imf.org/external/datamapper/api/v1/{ind}/{paises}"
"""API do DataMapper do FMI."""

PAISES = {"CHN": "China", "EURO": "Área do euro", "WEOWORLD": "Mundo", "USA": "EUA"}
"""Códigos do DataMapper → nomes."""

INDICADORES = {"NGDP_RPCH": "PIB real (%)", "PCPIPCH": "Inflação média (%)"}
"""Indicadores do WEO."""

PREMISSAS = Path(__file__).resolve().parent / "premissas.toml"
"""Premissas do WEO digitadas pelo analista (alternativa à API)."""

FRED = {"pib_ea": "CLVMNACSCAB1GQEA19", "hicp_ea": "CP0000EZ19M086NEST", "deposito_bce": "ECBDFR"}
"""FRED: PIB real da área do euro (milhões de euros encadeados, trimestral, com
ajuste), HICP (índice 2015 = 100, mensal) e taxa de depósito do BCE (% a.a.,
diária)."""


URL_OCDE = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_KEI@DF_KEI,/CHN......?startPeriod=2004&format=csvfile"
"""Key Economic Indicators da OCDE para a China (CSV)."""

CHINA = {"pib": ("Q", "B1GQ_Q", "PIB real, em 4 trimestres"), "exportacoes": ("M", "EX", "Exportações em dólares, 12 meses"),
         "importacoes": ("M", "IM", "Importações em dólares, 12 meses"), "cpi": ("M", "CP", "Preços ao consumidor, 12 meses")}
"""Série → frequência, medida da OCDE e nome; todas em variação sobre um ano antes, %."""


def china():
    """Indicadores recentes da China na OCDE, com cópia local.

    Returns
    -------
    series : dict
        Chave de `CHINA` → Series, variação sobre um ano antes, %, índice no
        início do período.
    fontes : dict
        Fonte efetiva de cada série.
    """
    memo = {}

    def ler(freq, medida):
        if "d" not in memo:
            memo["d"] = pd.read_csv(io.BytesIO(fdados.baixar(URL_OCDE, tentativas=2, timeout=120)), low_memory=False)
        d = memo["d"]
        x = d[(d["FREQ"] == freq) & (d["MEASURE"] == medida) & (d["TRANSFORMATION"] == "GY") & (d["UNIT_MEASURE"] == "GR")]
        i = pd.PeriodIndex(x["TIME_PERIOD"].str.replace("-Q", "Q"), freq=freq).to_timestamp()
        s = pd.Series(x["OBS_VALUE"].to_numpy(float), index=i).dropna().sort_index()
        if s.empty or s.index.has_duplicates:
            raise ValueError(f"OCDE: {medida} vazia ou repetida")
        return s
    out = {k: fdados.com_copia(f"ocde_china_{k}", lambda a=a, m=m: ler(a, m), "OCDE, Key Economic Indicators") for k, (a, m, _) in CHINA.items()}
    return {k: v[0] for k, v in out.items()}, {f"China, {CHINA[k][2]}": v[1] for k, v in out.items()}


def fmi(ind):
    """Valores anuais de um indicador do WEO para `PAISES`.

    Parameters
    ----------
    ind : str
        Código do indicador (`INDICADORES`).

    Returns
    -------
    pandas.DataFrame
        Índice anual (``int``), uma coluna por código de `PAISES`, %.
    """
    d = json.loads(fdados.baixar(URL_FMI.format(ind=ind, paises="/".join(PAISES)), timeout=120))
    v = d["values"][ind]
    return pd.DataFrame({p: pd.Series({int(a): float(x) for a, x in v.get(p, {}).items()}) for p in PAISES}).sort_index()


def premissas(caminho=PREMISSAS):
    """Premissas do WEO digitadas no arquivo de premissas.

    Parameters
    ----------
    caminho : pathlib.Path, default `PREMISSAS`
        Arquivo TOML.

    Returns
    -------
    tuple
        Indicador → DataFrame (como em `fmi`, só com o que foi digitado) e a
        edição do WEO (texto); ``({}, "")`` se vazio.
    """
    p = Path(caminho)
    if not p.exists():
        return {}, ""
    w = tomllib.loads(p.read_text()).get("weo", {})
    out = {}
    for ind in INDICADORES:
        t = pd.DataFrame({k: pd.Series({int(a): float(v) for a, v in (w.get(ind, {}).get(k) or {}).items()}, dtype=float)
                          for k in PAISES}).sort_index()
        if t.notna().any().any():
            out[ind] = t
    return out, w.get("edicao", "")


def coleta():
    """Premissas do FMI e séries do FRED, com cópia local.

    Ordem para o FMI: API do DataMapper; cópia local da última leitura;
    arquivo de premissas. Sem nenhum dos três, a edição sai sem as
    projeções.

    Returns
    -------
    dict
        ``fmi`` (indicador → DataFrame de `fmi`; vazio se não houver),
        ``series`` (chave de `FRED` → Series), ``china`` (`china`), ``fontes`` e ``avisos``.
    """
    fontes, out, avisos = {}, {}, []
    man, edicao = premissas()
    for ind in INDICADORES:
        arq = fdados.CACHE / f"fmi_{ind}.csv"
        try:
            out[ind] = fmi(ind)
            fdados.CACHE.mkdir(parents=True, exist_ok=True)
            out[ind].to_csv(arq, index_label="ano")
            fontes[f"FMI {ind}"] = "FMI, World Economic Outlook (DataMapper)"
        except Exception as e:  # noqa: BLE001
            if arq.exists():
                out[ind] = pd.read_csv(arq, index_col="ano")
                fontes[f"FMI {ind}"] = f"FMI, cópia local (download falhou: {e})"
            elif ind in man:
                out[ind] = man[ind]
                fontes[f"FMI {ind}"] = f"FMI, {edicao or 'WEO'}, digitado em satelites/mundo/premissas.toml (API indisponível: {e})"
            else:
                avisos.append(f"Sem as projeções do FMI ({INDICADORES[ind]}): a API recusou o acesso e o arquivo de premissas "
                              "está vazio. Digite a tabela do WEO em satelites/mundo/premissas.toml.")
    s = {}
    for k, c in FRED.items():
        s[k], fontes[f"FRED {c}"] = fdados.serie_fred(c)
    try:
        ch, f = china()
        fontes.update(f)
    except Exception as e:  # noqa: BLE001 — só acompanhamento
        ch = {}
        avisos.append(f"Sem os dados recentes da China: OCDE indisponível ({e}).")
    return {"fmi": out, "series": s, "china": ch, "fontes": fontes, "avisos": avisos}


def recentes(series):
    """Indicadores recentes da área do euro.

    Parameters
    ----------
    series : dict
        ``series`` de `coleta`.

    Returns
    -------
    dict
        ``pib`` (último trimestre, variação sobre o anterior anualizada e
        sobre o mesmo trimestre do ano anterior, %), ``hicp`` (último mês e
        variação em 12 meses, %) e ``deposito`` (última data e taxa, %).
    """
    p = series["pib_ea"].dropna()
    h = series["hicp_ea"].dropna()
    d = series["deposito_bce"].dropna()
    return {"pib": {"periodo": f"{pd.Timestamp(p.index[-1]).to_period('Q')}", "tri_anualizado": float(100 * ((p.iloc[-1] / p.iloc[-2]) ** 4 - 1)),
                    "anual": float(100 * (p.iloc[-1] / p.iloc[-5] - 1))},
            "hicp": {"periodo": f"{pd.Timestamp(h.index[-1]):%Y-%m}", "doze_meses": float(100 * (h.iloc[-1] / h.iloc[-13] - 1))},
            "deposito": {"data": f"{pd.Timestamp(d.index[-1]):%Y-%m-%d}", "taxa": float(d.iloc[-1])}}

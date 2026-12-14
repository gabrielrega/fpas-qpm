"""Coleta dos dados públicos e montagem da base trimestral do QPM.

Fontes: BCB (SGS), IBGE (SIDRA) e FRED (St. Louis Fed). Só dados públicos.
"""
from __future__ import annotations

import io
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

INICIO = "2004Q1"

SGS = {
    "pib_dessaz": 22109,   # PIB, índice encadeado dessazonalizado (tri)
    "ipca": 433,           # IPCA, variação mensal (%)
    "selic": 4189,         # Selic acumulada no mês, anualizada base 252 (% a.a.)
    "ptax": 3698,          # Câmbio R$/US$, venda, média do mês
}
FRED = {
    "us_pib": "GDPC1",      # PIB real dos EUA (tri)
    "us_pot": "GDPPOT",     # PIB potencial do CBO (tri)
    "us_cpi": "CPIAUCSL",   # CPI, dessazonalizado (mensal)
    "us_ff": "FEDFUNDS",    # Fed funds efetivo (mensal)
}

# Metas de inflação do CMN (% a.a.); a partir de 2025, meta contínua de 3%
METAS = {2004: 5.5, 2005: 4.5, **{a: 4.5 for a in range(2006, 2019)},
         2019: 4.25, 2020: 4.0, 2021: 3.75, 2022: 3.5, 2023: 3.25, 2024: 3.0}
META_CONTINUA = 3.0


CACHE = Path(__file__).resolve().parent.parent / "dados" / "cache"
NAVEGADOR = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _get(url, tentativas=4, timeout=60, ua="fpas-qpm/0.1"):
    erro = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            erro = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"falha ao baixar {url}: {erro}")


def sgs(codigo, inicio="01/01/2000"):
    base = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json"
    urls = [f"{base}&dataInicial={inicio}", base]
    # A API do SGS às vezes devolve uma página HTML de erro com status 200;
    # alterna entre a consulta com e sem data inicial
    for i in range(8):
        try:
            d = pd.DataFrame(json.loads(_get(urls[i % 2], tentativas=2)))
            break
        except (json.JSONDecodeError, RuntimeError):
            time.sleep(5 * (i + 1))
    else:
        raise RuntimeError(f"SGS {codigo}: resposta inválida em todas as tentativas")
    d["data"] = pd.to_datetime(d["data"], dayfirst=True)
    return d.set_index("data")["valor"].astype(float)


def fred(serie):
    """Série do FRED. Usa a API oficial se houver FRED_API_KEY (gratuita);
    senão, o CSV público do site, que às vezes não responde a servidores."""
    chave = os.environ.get("FRED_API_KEY")
    if chave:
        q = urllib.parse.urlencode({"series_id": serie, "api_key": chave, "file_type": "json"})
        obs = json.loads(_get(f"https://api.stlouisfed.org/fred/series/observations?{q}", timeout=90))["observations"]
        d = pd.DataFrame(obs)[["date", "value"]]
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}"
        d = pd.read_csv(io.BytesIO(_get(url, tentativas=2, timeout=60, ua=NAVEGADOR)))
    d.columns = ["data", "valor"]
    d["data"] = pd.to_datetime(d["data"])
    d["valor"] = pd.to_numeric(d["valor"], errors="coerce")
    return d.dropna().set_index("data")["valor"]


def _salvar_cache(nome, s):
    CACHE.mkdir(parents=True, exist_ok=True)
    s.rename("valor").to_csv(CACHE / f"{nome}.csv", index_label="data")


def _ler_cache(nome):
    f = CACHE / f"{nome}.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f, parse_dates=["data"]).set_index("data")["valor"]
    return d


OLINDA = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
HORIZONTE_META = 3  # meta percebida: mediana do Focus para o IPCA de 3 anos-calendário à frente


def _olinda(recurso, filtro, campos):
    q = urllib.parse.urlencode({"$filter": filtro, "$select": campos, "$format": "json",
                                "$top": "200000"}, quote_via=urllib.parse.quote)
    return pd.DataFrame(json.loads(_get(OLINDA + recurso + "?" + q, timeout=120))["value"])


def focus_anual():
    """Medianas diárias do Focus para o IPCA anual (Data, DataReferencia, Mediana)."""
    d = _olinda("ExpectativasMercadoAnuais", "Indicador eq 'IPCA' and baseCalculo eq 0",
                "Data,DataReferencia,Mediana")
    d["Data"] = pd.to_datetime(d["Data"])
    d["DataReferencia"] = d["DataReferencia"].astype(int)
    return d.sort_values("Data").reset_index(drop=True)


def focus_mensal(dias=45):
    """Última mediana do Focus para o IPCA de cada mês à frente (% no mês)."""
    ini = (pd.Timestamp.today() - pd.Timedelta(days=dias)).strftime("%Y-%m-%d")
    d = _olinda("ExpectativaMercadoMensais",
                f"Indicador eq 'IPCA' and baseCalculo eq 0 and Data ge '{ini}'",
                "Data,DataReferencia,Mediana")
    d["Data"] = pd.to_datetime(d["Data"])
    d = d.sort_values("Data").groupby("DataReferencia").last().reset_index()
    d["mes"] = pd.to_datetime(d["DataReferencia"], format="%m/%Y")
    return d.set_index("mes")["Mediana"].sort_index().rename_axis("data")


def meta_percebida(fa: pd.DataFrame) -> pd.Series:
    """Meta percebida trimestral: média no trimestre da mediana do Focus para o
    IPCA de HORIZONTE_META anos-calendário à frente."""
    h = fa["DataReferencia"] - fa["Data"].dt.year
    s = fa[h == HORIZONTE_META].set_index("Data")["Mediana"]
    return s.groupby(s.index.to_period("Q")).mean()


def ipca_dessaz_sidra():
    """IPCA dessazonalizado do IBGE (SIDRA, tabela 118), variação mensal."""
    url = "https://apisidra.ibge.gov.br/values/t/118/n1/all/v/all/p/all"
    linhas = json.loads(_get(url))
    cab, dados = linhas[0], linhas[1:]
    chave = {v: k for k, v in cab.items()}
    k_var, k_per, k_val = chave["Variável"], chave["Mês (Código)"], chave["Valor"]
    sel = [l for l in dados if "mensal" in l[k_var].lower()]
    idx = pd.to_datetime([l[k_per] for l in sel], format="%Y%m")
    val = pd.to_numeric(pd.Series([l[k_val] for l in sel]), errors="coerce").values
    return pd.Series(val, index=idx).dropna().sort_index()


def dessazonalizar(m: pd.Series, anos=10):
    """Reserva: fatores aditivos por mês (desvio da média móvel centrada de 12
    meses, últimos `anos` anos), normalizados para somar zero."""
    mm = m.rolling(13, center=True).apply(
        lambda x: (x[0] / 2 + x[1:-1].sum() + x[-1] / 2) / 12, raw=True)
    dev = (m - mm).dropna()
    dev = dev[dev.index >= dev.index.max() - pd.DateOffset(years=anos)]
    f = dev.groupby(dev.index.month).mean()
    f = f - f.mean()
    return m - m.index.month.map(f).values


def _tri(s: pd.Series, como="media", completos=True):
    """Agrega série mensal para trimestral, descartando trimestres incompletos."""
    q = s.index.to_period("Q")
    g = s.groupby(q)
    out = g.mean() if como == "media" else g.apply(como)
    if completos:
        out = out[g.count() == 3]
    return out


def baixar():
    """Baixa tudo e devolve (dict de séries brutas, dict de metadados)."""
    bruto, meta = {}, {"fontes": {}}
    for nome, cod in SGS.items():
        try:
            bruto[nome] = sgs(cod)
            _salvar_cache(nome, bruto[nome])
            meta["fontes"][nome] = f"BCB SGS {cod}"
        except Exception as e:  # noqa: BLE001
            c = _ler_cache(nome)
            if c is None:
                raise
            bruto[nome] = c
            meta["fontes"][nome] = f"BCB SGS {cod}, cópia local até {c.index.max():%m/%Y} (download falhou: {e})"
    try:
        bruto["ipca_sa"] = ipca_dessaz_sidra()
        _salvar_cache("ipca_sa", bruto["ipca_sa"])
        meta["fontes"]["ipca_sa"] = "IBGE SIDRA 118 (IPCA dessazonalizado)"
    except Exception as e:  # noqa: BLE001
        c = _ler_cache("ipca_sa")
        if c is not None and c.index.max() >= bruto["ipca"].index.max():
            bruto["ipca_sa"] = c
            meta["fontes"]["ipca_sa"] = f"IBGE SIDRA 118, cópia local até {c.index.max():%m/%Y} (download falhou: {e})"
        else:
            bruto["ipca_sa"] = dessazonalizar(bruto["ipca"])
            meta["fontes"]["ipca_sa"] = f"IPCA (SGS 433) dessazonalizado pelo pipeline; SIDRA falhou: {e}"
    # Focus (expectativas) e meta Selic vigente
    for nome, func, rot in [
        ("focus_anual", focus_anual, "BCB Focus, IPCA anual (Olinda)"),
        ("focus_mensal", focus_mensal, "BCB Focus, IPCA mensal (Olinda)"),
        ("selic_meta", lambda: sgs(432, (pd.Timestamp.today() - pd.Timedelta(days=120)).strftime("%d/%m/%Y")),
         "BCB SGS 432 (meta Selic)"),
    ]:
        try:
            bruto[nome] = func()
            if nome == "focus_anual":
                CACHE.mkdir(parents=True, exist_ok=True)
                bruto[nome].to_csv(CACHE / "focus_anual.csv", index=False)
            else:
                _salvar_cache(nome, bruto[nome])
            meta["fontes"][nome] = rot
        except Exception as e:  # noqa: BLE001
            f = CACHE / f"{nome}.csv"
            if not f.exists():
                meta["fontes"][nome] = f"{rot} indisponível: {e}"
                continue
            if nome == "focus_anual":
                c = pd.read_csv(f, parse_dates=["Data"])
                fim = c["Data"].max()
            else:
                c = _ler_cache(nome)
                fim = c.index.max()
            bruto[nome] = c
            meta["fontes"][nome] = f"{rot}, cópia local até {fim:%d/%m/%Y} (download falhou: {e})"

    # Séries externas: se a fonte falhar, usa a última cópia baixada (dados/cache)
    fred_fora = None
    for nome, cod in FRED.items():
        try:
            if fred_fora:  # se o FRED não respondeu uma vez, não insiste nas outras séries
                raise RuntimeError(fred_fora)
            bruto[nome] = fred(cod)
            _salvar_cache(nome, bruto[nome])
            meta["fontes"][nome] = f"FRED {cod}" + (" (API)" if os.environ.get("FRED_API_KEY") else "")
        except Exception as e:  # noqa: BLE001
            fred_fora = fred_fora or f"FRED sem resposta ({e})"
            c = _ler_cache(nome)
            if c is not None:
                bruto[nome] = c
                meta["fontes"][nome] = f"FRED {cod}, cópia local até {c.index.max():%m/%Y} (download falhou: {e})"
            else:
                meta["fontes"][nome] = f"FRED {cod} indisponível: {e}"
    return bruto, meta


def montar(bruto):
    """Base trimestral nas unidades do modelo (ver qpm/modelo.py)."""
    def taxa(x):  # % comum -> 100*log(1+x/100)
        return 100 * np.log1p(x / 100)

    pib = bruto["pib_dessaz"]
    pib.index = pib.index.to_period("Q")
    base = pd.DataFrame(index=pd.period_range(INICIO, pib.index.max(), freq="Q"))

    base["L_GDP"] = 100 * np.log(pib / pib[INICIO])

    fator = (1 + bruto["ipca_sa"] / 100)
    base["DLA_CPI"] = 400 * np.log(_tri(fator, lambda x: x.prod()))

    anos = base.index.year
    meta_cmn = pd.Series([METAS.get(a, META_CONTINUA) for a in anos], index=base.index, dtype=float)
    base["META_CMN"] = meta_cmn
    # Meta percebida: Focus de longo prazo; meta do CMN só onde o Focus falta
    if "focus_anual" in bruto:
        mp = meta_percebida(bruto["focus_anual"]).reindex(base.index)
        base["META_PERCEBIDA"] = mp.fillna(meta_cmn)
    else:
        base["META_PERCEBIDA"] = meta_cmn
    base["D4L_CPI_TAR"] = taxa(base["META_PERCEBIDA"])
    base["RS"] = taxa(_tri(bruto["selic"]))

    # Câmbio real bilateral R$/US$: PTAX * CPI EUA / IPCA
    p_br = (1 + bruto["ipca"] / 100).cumprod()
    ptax = bruto["ptax"]
    if "us_cpi" in bruto:
        z = (ptax * bruto["us_cpi"].reindex(ptax.index) / p_br.reindex(ptax.index)).dropna()
        z = _tri(z)
        base["L_Z"] = 100 * np.log(z / z[INICIO])
    else:
        base["L_Z"] = np.nan
    base["PTAX"] = _tri(ptax)

    if "us_pib" in bruto and "us_pot" in bruto:
        up = bruto["us_pib"]; up.index = up.index.to_period("Q")
        pot = bruto["us_pot"]; pot.index = pot.index.to_period("Q")
        base["L_GDP_RW_GAP"] = 100 * np.log(up / pot.reindex(up.index))
    else:
        base["L_GDP_RW_GAP"] = np.nan
    if "us_cpi" in bruto:
        cq = _tri(bruto["us_cpi"])
        base["DLA_CPI_RW"] = 400 * np.log(cq / cq.shift(1))
    else:
        base["DLA_CPI_RW"] = np.nan
    if "us_ff" in bruto:
        base["RS_RW"] = taxa(_tri(bruto["us_ff"]))
    else:
        base["RS_RW"] = np.nan

    base = base.loc[INICIO:]
    base.index.name = "trimestre"
    return base


def parcial(bruto, ultimo):
    """Médias do trimestre seguinte ao último da base, com os meses já
    divulgados. Ajudam o analista a decidir os tunes do trimestre corrente."""
    alvo = ultimo + 1
    out = {"trimestre": str(alvo), "series": {}}
    for nome, rot, como in [("selic", "Selic (% a.a.)", "media"),
                            ("ptax", "Câmbio R$/US$", "media"),
                            ("ipca", "IPCA no mês (%)", "lista")]:
        s = bruto[nome]
        s = s[s.index.to_period("Q") >= alvo]
        if s.empty:
            continue
        meses = [d.strftime("%m/%Y") for d in s.index]
        if como == "media":
            out["series"][nome] = {"rotulo": rot, "valor": round(float(s.mean()), 4), "meses": meses}
        else:
            out["series"][nome] = {"rotulo": rot, "valores": [round(float(v), 2) for v in s], "meses": meses}
    return out


def fatores_sazonais_ipca(bruto, anos=5):
    """Fator sazonal implícito do IBGE por mês (IPCA bruto − dessazonalizado),
    média dos últimos `anos` anos. Serve para dessazonalizar o Focus mensal."""
    dif = (bruto["ipca"] - bruto["ipca_sa"]).dropna()
    dif = dif[dif.index >= dif.index.max() - pd.DateOffset(years=anos)]
    return dif.groupby(dif.index.month).mean()


def curto_prazo(bruto, ultimo):
    """Bloco de curto prazo: tunes automáticos para os primeiros trimestres da
    projeção, com dados já divulgados e, onde faltam, o Focus.

    - IPCA (tri anualizado, dessazonalizado) em T+1 e T+2: meses divulgados do
      IPCA dessazonalizado do IBGE; meses à frente pela mediana do Focus mensal,
      dessazonalizada com os fatores implícitos do IBGE.
    - Selic em T+1: média dos meses divulgados; meses à frente pela meta vigente.
    - Câmbio em T+1: média da PTAX nos meses divulgados; meses à frente pelo último mês.
    Devolve uma lista de tunes {"var", "trimestre", "valor", "fonte", "auto": True}.
    """
    tunes = []
    fs = fatores_sazonais_ipca(bruto)
    fm = bruto.get("focus_mensal")
    for k in (1, 2):
        q = ultimo + k
        meses = pd.period_range(q.start_time, q.end_time, freq="M").to_timestamp()
        vals, orig = [], []
        for m in meses:
            if m in bruto["ipca_sa"].index:
                vals.append(bruto["ipca_sa"][m]); orig.append("IBGE")
            elif fm is not None and m in fm.index:
                vals.append(fm[m] - fs.get(m.month, 0.0)); orig.append("Focus")
            else:
                break
        if len(vals) == 3:
            fator = np.prod([1 + v / 100 for v in vals])
            anual = (fator ** 4 - 1) * 100
            desc = ", ".join(f"{m:%m/%y} {o}" for m, o in zip(meses, orig))
            tunes.append({"var": "DLA_CPI", "trimestre": str(q), "valor": round(float(anual), 3),
                          "fonte": f"IPCA dessaz.: {desc}", "auto": True})

    q = ultimo + 1
    meses = pd.period_range(q.start_time, q.end_time, freq="M").to_timestamp()
    sel = bruto["selic"]
    feitos = [m for m in meses if m in sel.index]
    if feitos:
        if "selic_meta" in bruto and len(bruto["selic_meta"]):
            resto, rot = float(bruto["selic_meta"].iloc[-1]), "meta vigente"
        else:
            resto, rot = float(sel[feitos[-1]]), "último mês"
        vals = [float(sel[m]) if m in sel.index else resto for m in meses]
        desc = f"Selic: {len(feitos)} mês(es) realizados" + (
            f"; demais pela {rot} ({resto:.2f}%)" if len(feitos) < 3 else "")
        tunes.append({"var": "RS", "trimestre": str(q), "valor": round(float(np.mean(vals)), 3),
                      "fonte": desc, "auto": True})
    ptax = bruto["ptax"]
    feitos = [m for m in meses if m in ptax.index]
    if feitos:
        ult = float(ptax[feitos[-1]])
        vals = [float(ptax[m]) if m in ptax.index else ult for m in meses]
        tunes.append({"var": "S", "trimestre": str(q), "valor": round(float(np.mean(vals)), 4),
                      "fonte": f"PTAX: {len(feitos)} mês(es) realizados; demais pelo último mês",
                      "auto": True})
    return tunes

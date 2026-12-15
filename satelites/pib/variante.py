"""Segunda variante do nowcast do PIB: IMFNow e horizonte t+1.

- **IMFNow** (FMI, WP/26/240): conjunto de modelos de aprendizado de máquina
  e fatores, calibrado no repositório público ``gabrielrega/imfnow-teste``
  com os mesmos indicadores das bridge equations (IBC-Br, PIM e PMC). O
  satélite lê os resultados publicados no ramo ``resultados`` (nowcast do
  trimestre-alvo e pseudo-fora da amostra por meses de informação) e os
  compara com o AR(1) e as bridges nos mesmos trimestres. Os
  hiperparâmetros do IMFNow são calibrados na amostra completa, o que o
  favorece um pouco na avaliação; por isso ele entra como comparação e não
  é escolhido sozinho como modelo preferido.
- **t+1**: o trimestre seguinte ao alvo por um AR(1) do PIB, alimentado pelo
  nowcast do alvo. Avaliado fora da amostra contra o AR(1) em dois passos a
  partir do último PIB divulgado.
"""
from __future__ import annotations

import io
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import dados as D

REPO = "gabrielrega/imfnow-teste"
"""Repositório público com as rodadas do IMFNow."""
RAMO = "resultados"
"""Ramo com as saídas das rodadas."""
CACHE = D.CACHE / "imfnow"
"""Cópia local da última rodada lida."""
COVID = ("2020-01-01", "2021-12-31")
"""Trimestres fora das métricas ex-COVID."""


def _baixar(caminho):
    url = f"https://raw.githubusercontent.com/{REPO}/{RAMO}/{caminho}"
    return D._get(url, timeout=60)


def _pasta_mais_recente():
    """Última pasta ``rodada-bridge-<id>`` do ramo de resultados (API do GitHub)."""
    url = f"https://api.github.com/repos/{REPO}/git/trees/{RAMO}?recursive=1"
    arv = json.loads(D._get(url, timeout=60))["tree"]
    pastas = {p["path"].split("/")[0] for p in arv if p["path"].startswith("rodada-bridge-")}
    return max(pastas, key=lambda s: int(s.rsplit("-", 1)[1]))


def resultados():
    """Última rodada do IMFNow com os indicadores das bridges.

    Baixa do GitHub e guarda uma cópia em `CACHE`; sem rede, usa a cópia.

    Returns
    -------
    dict or None
        ``pasta`` (rodada lida), ``nowcast`` (DataFrame ``date, .pred,
        .pred_lower, .pred_upper``, PIB QoQ dessazonalizado, %, banda de
        90%), ``oos`` (``{m: DataFrame}`` com ``origem, modelo, pred,
        melhor_modelo``), ``melhor`` (modelo escolhido pelo IMFNow) e
        ``fonte``; ``None`` se não houver nem rede nem cópia.
    """
    arquivos = {"nowcast": "bridge-tuning/nowcast.csv", "resumo": "bridge-tuning/resumo_execucao.txt",
                **{f"oos{m}": f"bridge-oos-m{m}/oos_imfnow_m{m}.csv" for m in (1, 2, 3)}}
    fonte = None
    try:
        pasta = _pasta_mais_recente()
        conteudo = {k: _baixar(f"{pasta}/{v}") for k, v in arquivos.items()}
        CACHE.mkdir(parents=True, exist_ok=True)
        for k, b in conteudo.items():
            (CACHE / f"{k}.txt").write_bytes(b)
        (CACHE / "pasta.txt").write_text(pasta)
        fonte = f"GitHub {REPO}@{RAMO}/{pasta}"
    except Exception as e:  # noqa: BLE001 - cai na cópia local
        if not (CACHE / "pasta.txt").exists():
            return None
        pasta = (CACHE / "pasta.txt").read_text().strip()
        conteudo = {k: (CACHE / f"{k}.txt").read_bytes() for k in arquivos}
        fonte = f"cópia local de {REPO}/{pasta} (download falhou: {e})"
    ler = lambda b: pd.read_csv(io.BytesIO(b))
    resumo = dict(l.split(": ", 1) for l in conteudo["resumo"].decode().splitlines() if ": " in l)
    return {"pasta": pasta, "nowcast": ler(conteudo["nowcast"]), "oos": {m: ler(conteudo[f"oos{m}"]) for m in (1, 2, 3)},
            "melhor": resumo.get("melhor_modelo", ""), "fonte": fonte}


def _tri(rotulo):
    """'2026T3' ou '2026-07-01' -> Timestamp do início do trimestre."""
    s = str(rotulo)
    if "T" in s and "-" not in s:
        a, q = s.split("T")
        return pd.Period(f"{a}Q{q}", freq="Q").start_time
    return pd.Period(pd.Timestamp(s), freq="Q").start_time


def _fora_covid(idx):
    return (idx < pd.Timestamp(COVID[0])) | (idx > pd.Timestamp(COVID[1]))


def avaliar_imfnow(imf, oos: pd.DataFrame):
    """Erro do IMFNow fora da amostra, nos trimestres do pseudo-OOS das bridges.

    Parameters
    ----------
    imf : dict
        Saída de `resultados`.
    oos : pandas.DataFrame
        CSV longo da pipeline do PIB (``tipo == "pseudo_oos"``), com
        ``trimestre``, ``modelo``, ``meses_info``, ``pib_qoq_obs`` e
        ``pib_qoq_pred`` (%).

    Returns
    -------
    dict
        ``{m: {"RMSE", "n", "RMSE_AR1", "dm": {"estat", "p"}}}``, ex-COVID, em
        p.p. de QoQ; DM negativo: o IMFNow erra menos que o AR(1).
    """
    from fpas.avaliacao import diebold_mariano
    o = oos[oos["tipo"] == "pseudo_oos"].copy()
    o["t"] = o["trimestre"].map(_tri)
    out = {}
    for m in (1, 2, 3):
        f = imf["oos"][m]
        f = f[f["modelo"] == f["melhor_modelo"]].copy()
        f["t"] = f["origem"].map(_tri)
        ar = o[(o["modelo"] == "AR(1)") & (o["meses_info"] == m)].set_index("t")
        j = f.set_index("t")[["pred"]].join(ar[["pib_qoq_obs", "pib_qoq_pred"]], how="inner")
        j = j[_fora_covid(j.index)]
        if j.empty:
            continue
        e = j["pib_qoq_obs"] - j["pred"]; eb = j["pib_qoq_obs"] - j["pib_qoq_pred"]
        dm = diebold_mariano(e.to_numpy(), eb.to_numpy(), 1)
        out[m] = {"RMSE": round(float(np.sqrt((e**2).mean())), 3), "n": int(len(e)),
                  "RMSE_AR1": round(float(np.sqrt((eb**2).mean())), 3), "dm": dm}
    return out


def nowcast_imfnow(imf, alvo):
    """Nowcast do IMFNow para o trimestre-alvo, se a rodada estiver em dia.

    Parameters
    ----------
    imf : dict
        Saída de `resultados`.
    alvo : str
        Trimestre-alvo (``"2026T4"``).

    Returns
    -------
    dict or None
        ``pib_qoq``, ``ic90_lo`` e ``ic90_hi`` (%), ou ``None`` se a rodada
        não tem o alvo (ficou para trás).
    """
    n = imf["nowcast"].copy()
    n["t"] = n["date"].map(_tri)
    l = n[n["t"] == _tri(alvo)]
    if l.empty:
        return None
    l = l.iloc[-1]
    return {"pib_qoq": round(float(l[".pred"]), 2), "ic90_lo": round(float(l[".pred_lower"]), 2),
            "ic90_hi": round(float(l[".pred_upper"]), 2)}


def _ar1(y):
    x = y[:-1]; z = y[1:]
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, z, rcond=None)[0]
    return float(b[0]), float(b[1])


def t_mais_1(oos: pd.DataFrame, modelo, m, nowcast, alvo, inicio_oos="2012-01-01"):
    """PIB do trimestre seguinte ao alvo: AR(1) alimentado pelo nowcast.

    Parameters
    ----------
    oos : pandas.DataFrame
        CSV longo da pipeline do PIB.
    modelo : str
        Modelo do nowcast usado (o preferido).
    m : int
        Meses de informação do nowcast.
    nowcast : float
        Nowcast do alvo, QoQ %.
    alvo : str
        Trimestre-alvo (``"2026T4"``).
    inicio_oos : str, default "2012-01-01"
        Primeiro trimestre avaliado.

    Returns
    -------
    dict
        ``trimestre`` (``"2027T1"``), ``pib_qoq`` (%), ``ic90_lo``,
        ``ic90_hi``, ``rmse`` (ex-COVID, do AR com nowcast), ``rmse_ar2``
        (AR(1) em dois passos a partir do último PIB divulgado) e ``n``.
    """
    o = oos[oos["tipo"] == "pseudo_oos"].copy()
    o["t"] = o["trimestre"].map(_tri)
    obs = o.groupby("t")["pib_qoq_obs"].first().sort_index()
    now = o[(o["modelo"] == modelo) & (o["meses_info"] == m)].set_index("t")["pib_qoq_pred"]
    ok = _fora_covid(obs.index)
    e1, e2 = [], []
    datas = list(obs.index)
    for i, t in enumerate(datas[:-1]):
        t1 = datas[i + 1]
        if t < pd.Timestamp(inicio_oos) or t not in now.index or t1 != t + pd.offsets.QuarterBegin(1, startingMonth=1):
            continue
        hist = obs[(obs.index < t) & ok].to_numpy()
        if len(hist) < 12 or not _fora_covid(pd.DatetimeIndex([t1]))[0]:
            continue
        c, phi = _ar1(hist)
        y_ant = obs[obs.index < t].iloc[-1]
        e1.append(obs[t1] - (c + phi * now[t]))
        e2.append(obs[t1] - (c + phi * (c + phi * y_ant)))
    c, phi = _ar1(obs[ok].to_numpy())
    prev = c + phi * nowcast
    r1 = float(np.sqrt(np.mean(np.square(e1)))) if e1 else np.nan
    prox = pd.Period(_tri(alvo), freq="Q") + 1
    return {"trimestre": f"{prox.year}T{prox.quarter}", "pib_qoq": round(prev, 2), "ic90_lo": round(prev - 1.645 * r1, 2),
            "ic90_hi": round(prev + 1.645 * r1, 2), "rmse": round(r1, 3),
            "rmse_ar2": round(float(np.sqrt(np.mean(np.square(e2)))), 3) if e2 else None, "n": len(e1),
            "ar1": {"c": round(c, 3), "phi": round(phi, 3)}}

"""Modelo do satélite de petróleo: trajetória do Brent pela EIA.

* **Premissa:** o Short-Term Energy Outlook (STEO) da EIA, mês a mês até o
  fim do ano seguinte (tabela 2, série ``BREPUUS``), em médias trimestrais.
* **Trimestre corrente:** a média diária já observada (EIA, Brent spot) e o
  STEO nos meses que faltam.
* **Cenários alto e baixo:** a premissa vezes ``exp(±1,645·σ·√h)``, com ``σ``
  o desvio da variação trimestral do log do Brent desde 2004 e ``h`` os
  trimestres à frente.
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

from fpas import dados as fdados

URL_STEO = "https://www.eia.gov/outlooks/steo/xls/STEO_m.xlsx"
"""Planilha mensal do STEO (EIA)."""

SERIE = "BREPUUS"
"""Código do Brent spot no STEO (US$/barril)."""

Z90 = 1.645
"""Quantil normal da faixa de 90%."""


def steo():
    """Brent do STEO, mensal (histórico recente e projeção), e a data da edição.

    Returns
    -------
    tuple
        ``pandas.Series`` mensal (US$/barril, índice ``PeriodIndex``) e a
        data da previsão (texto), com cópia local em
        ``dados/cache/steo_brent.csv``.
    """
    arq = fdados.CACHE / "steo_brent.csv"
    try:
        d = pd.read_excel(io.BytesIO(fdados.baixar(URL_STEO, timeout=180)), sheet_name="2tab", header=None,
                          engine="calamine")
        anos = d.iloc[2, 2:].ffill()
        meses = d.iloc[3, 2:]
        lin = d[d.iloc[:, 0].astype(str).str.strip() == SERIE].iloc[0, 2:]
        idx = pd.PeriodIndex([pd.Period(f"{int(a)}-{m}", freq="M") for a, m in zip(anos, meses)], freq="M")
        s = pd.Series(pd.to_numeric(lin.values, errors="coerce"), index=idx).dropna()
        try:
            data = pd.to_datetime(str(d.iloc[3, 0]).strip()).strftime("%d/%m/%Y")
        except (ValueError, TypeError):
            data = str(d.iloc[3, 0]).strip()
        fdados.CACHE.mkdir(parents=True, exist_ok=True)
        s.rename(data).to_frame().to_csv(arq, index_label="mes")
        return s, data, "EIA, Short-Term Energy Outlook"
    except Exception as e:  # noqa: BLE001
        if not arq.exists():
            raise
        t = pd.read_csv(arq, index_col="mes")
        s = pd.Series(t.iloc[:, 0].values, index=pd.PeriodIndex(t.index, freq="M"))
        return s, t.columns[0], f"EIA STEO, cópia local (download falhou: {e})"


def volatilidade(diario):
    """Desvio da variação trimestral do log do Brent (média do trimestre) desde 2004.

    Parameters
    ----------
    diario : pandas.Series
        Brent diário.

    Returns
    -------
    float
        Desvio-padrão de Δlog, em fração (0,15 = 15%).
    """
    q = diario.groupby(diario.index.to_period("Q")).mean()
    return float(np.log(q).diff().loc["2004Q1":].std())


def trajetoria(st, diario, q0, ate=None):
    """Brent trimestral: observado no que já saiu, STEO no resto.

    Parameters
    ----------
    st : pandas.Series
        Saída de `steo` (mensal).
    diario : pandas.Series
        Brent diário (EIA).
    q0 : pandas.Period
        Primeiro trimestre da trajetória.
    ate : pandas.Period, optional
        Último trimestre (padrão: o último completo no STEO).

    Returns
    -------
    pandas.DataFrame
        Índice trimestral; ``brent`` (US$/barril), ``dias_obs`` (dias com
        dado observado) e ``meses_steo`` (meses pelo STEO).
    """
    dm = diario.groupby(diario.index.to_period("M"))
    obs_m, n_m = dm.mean(), dm.count()
    ult_dia = diario.index.max()
    ate = ate or st.index.max().asfreq("Q") - (0 if st.index.max().month % 3 == 0 else 1)
    lin = []
    for q in pd.period_range(q0, ate, freq="Q"):
        dias = diario[(diario.index >= q.start_time) & (diario.index <= q.end_time)]
        meses = pd.period_range(q.asfreq("M", "start"), q.asfreq("M", "end"), freq="M")
        vals, nst = [], 0
        for m in meses:
            if m.end_time < ult_dia and m in obs_m.index:
                vals.append(float(obs_m[m]))
            elif m in obs_m.index and m.start_time <= ult_dia:
                # mês corrente: dias observados e o STEO no resto, ponderados por dias úteis
                nd = int(n_m[m]); tot = len(pd.bdate_range(m.start_time, m.end_time))
                rest = max(tot - nd, 0)
                vals.append((obs_m[m] * nd + st.get(m, obs_m[m]) * rest) / max(nd + rest, 1))
                nst += 1 if rest else 0
            else:
                vals.append(float(st.get(m, np.nan)))
                nst += 1
        lin.append({"trimestre": q, "brent": float(np.mean(vals)), "dias_obs": len(dias), "meses_steo": nst})
    return pd.DataFrame(lin).set_index("trimestre")


def cenarios(traj, sigma, q_ref):
    """Cenários alto e baixo em torno da trajetória.

    Parameters
    ----------
    traj : pandas.DataFrame
        Saída de `trajetoria`.
    sigma : float
        Saída de `volatilidade`.
    q_ref : pandas.Period
        Trimestre da informação (h = 0).

    Returns
    -------
    pandas.DataFrame
        ``baixo``, ``base`` e ``alto`` (US$/barril).
    """
    h = np.array([max((q - q_ref).n, 0) for q in traj.index], float)
    # no trimestre corrente, a incerteza é só a dos meses pelo STEO
    h = np.where(h == 0, traj["meses_steo"].values / 3, h)
    f = np.exp(Z90 * sigma * np.sqrt(h))
    return pd.DataFrame({"baixo": traj["brent"] / f, "base": traj["brent"], "alto": traj["brent"] * f}, index=traj.index)

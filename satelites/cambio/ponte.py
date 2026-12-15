"""Ponte do satélite de câmbio para o QPM: câmbio do trimestre corrente e
prêmio de risco doméstico."""
from __future__ import annotations

import numpy as np
import pandas as pd

from fpas.satelite import sugestao


def cambio_trimestre(ptax: pd.Series, trimestre: str, janela_vol=250):
    """Câmbio médio do trimestre: PTAX observada e passeio aleatório no resto.

    Parameters
    ----------
    ptax : pandas.Series
        PTAX diária, R$/US$.
    trimestre : str
        Trimestre (``"2026Q4"``).
    janela_vol : int, default 250
        Dias úteis para a volatilidade diária do log da PTAX.

    Returns
    -------
    dict or None
        ``media`` (R$/US$), ``banda`` (90%), ``dias_obs`` e ``dias_total``
        (dias úteis), ou ``None`` se o trimestre não tem dado ou já acabou.
    """
    p = pd.Period(trimestre, freq="Q")
    dias = pd.bdate_range(p.start_time, p.end_time.normalize())
    obs = ptax[(ptax.index >= p.start_time) & (ptax.index <= p.end_time)].dropna()
    if obs.empty:
        return None
    m = int((dias > obs.index[-1]).sum())
    n = len(obs) + m
    if m == 0:
        return None
    ult = float(obs.iloc[-1])
    sig = float(np.log(ptax.dropna()).diff().iloc[-janela_vol:].std())
    media = (obs.sum() + m * ult) / n
    # variância da média de um passeio aleatório nos m dias restantes (em log)
    dp = ult * sig * np.sqrt(m * (m + 1) * (2 * m + 1) / 6) / n
    return {"media": float(media), "banda": (float(media - 1.645 * dp), float(media + 1.645 * dp)),
            "dias_obs": len(obs), "dias_total": n}


def sugestoes(ptax, trimestre, rr_bar=None, risco_br10y=None, desde=None, origem=""):
    """Sugestões de tune: câmbio do trimestre e juro neutro pelo risco doméstico.

    Parameters
    ----------
    ptax : pandas.Series
        PTAX diária, R$/US$.
    trimestre : str
        Trimestre corrente (o primeiro sem dado no QPM).
    rr_bar : float, optional
        Juro real neutro do QPM no último trimestre do histórico, % a.a.
    risco_br10y : numpy.ndarray, optional
        Contribuição acumulada do choque de risco doméstico ao juro de 10 anos
        desde `desde`, um valor por sorteio, p.p.
    desde : str, optional
        Data de início da contribuição (fim do último trimestre do QPM).
    origem : str
        Último dia de dado.

    Returns
    -------
    list of dict
        ``S`` (média do trimestre, banda de 90% pelo passeio aleatório) e, se
        houver `rr_bar`, ``RR_BAR`` (neutro do último trimestre mais o efeito do
        risco doméstico sobre o juro de 10 anos, banda de 90% dos sorteios).
    """
    out = []
    c = cambio_trimestre(ptax, trimestre)
    if c:
        out.append(sugestao("S", trimestre, c["media"], f"satélite câmbio, PTAX até {origem}",
                            f"{c['dias_obs']} de {c['dias_total']} dias observados; resto pelo último valor", c["banda"]))
    if rr_bar is not None and risco_br10y is not None and len(risco_br10y):
        v = float(np.mean(risco_br10y))
        lo, hi = np.percentile(risco_br10y, [5, 95])
        out.append(sugestao("RR_BAR", trimestre, rr_bar + v, f"satélite câmbio, risco doméstico até {origem}",
                            f"neutro de {f'{rr_bar:.2f}'.replace('.', ',')}% {f'{v:+.2f}'.replace('.', ',').replace('-', '−')} p.p. "
                            f"do risco doméstico no juro de 10 anos desde {desde}",
                            (rr_bar + lo, rr_bar + hi)))
    return out

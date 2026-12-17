"""Coleta das séries das projeções do câmbio (BEER e a termo).

Tudo público: BCB SGS, FRED e Ipeadata, com cópia local em ``dados/cache``
(`fpas.dados`). ``python -m satelites.cambio.coleta_projecao`` baixa tudo e
mostra o último valor de cada série, para conferir os códigos.
"""
from __future__ import annotations

from fpas import dados as fdados

SGS = {
    "ativo_pii": (24011, "Posição de investimento internacional, ativo, estoque, US$ milhões (trimestral)"),
    "passivo_pii": (24040, "Posição de investimento internacional, passivo, estoque, US$ milhões (trimestral)"),
    "pib_usd_12m": (4385, "PIB acumulado em 12 meses, US$ milhões (mensal)"),
    "ocupados": (24379, "Pessoas ocupadas, PNAD Contínua, mil (mensal, trimestre móvel)"),
    "selic": (4189, "Selic acumulada no mês, anualizada, % a.a."),
    "ptax": (3698, "PTAX, média mensal de venda, R$/US$"),
}
"""Séries do SGS: chave → (código, descrição)."""

FRED = {
    "pop_br": ("POPTOTBRA647NWDB", "População do Brasil, anual (Banco Mundial)"),
    "emprego_us": ("CE16OV", "Emprego civil dos EUA, mil, mensal"),
    "pib_us": ("GDPC1", "PIB real dos EUA, US$ bilhões de 2017, trimestral"),
    "inf_esp_us": ("EXPINF1YR", "Inflação esperada em 1 ano, EUA (Fed de Cleveland), %, mensal"),
    "fed_funds": ("FEDFUNDS", "Fed funds efetivo, % a.a., mensal"),
    "cpi_us": ("CPIAUCSL", "CPI dos EUA, índice, mensal"),
    "ust_3m": ("DGS3MO", "Treasury de 3 meses, % a.a., diária"),
    "ust_6m": ("DGS6MO", "Treasury de 6 meses, % a.a., diária"),
    "ust_1a": ("DGS1", "Treasury de 1 ano, % a.a., diária"),
    "ust_2a": ("DGS2", "Treasury de 2 anos, % a.a., diária"),
    "ust_3a": ("DGS3", "Treasury de 3 anos, % a.a., diária"),
}
"""Séries do FRED: chave → (código, descrição)."""

IPEA = {
    "termos_troca": ("FUNCEX12_TTR12", "Termos de troca, Funcex, índice (média 2018 = 100), mensal"),
}
"""Séries do Ipeadata: chave → (código, descrição)."""


def coleta():
    """Baixa (ou lê da cópia local) todas as séries das projeções do câmbio.

    Returns
    -------
    dict
        Uma ``pandas.Series`` por chave de `SGS`, `FRED` e `IPEA`, mais
        ``fontes`` (chave → fonte efetiva).
    """
    out, fontes = {}, {}
    for k, (c, _) in SGS.items():
        out[k], fontes[k] = fdados.serie_sgs(c)
    for k, (c, _) in FRED.items():
        out[k], fontes[k] = fdados.serie_fred(c)
    for k, (c, _) in IPEA.items():
        out[k], fontes[k] = fdados.serie_ipeadata(c)
    out["fontes"] = fontes
    return out


def main():
    """Linha de comando: baixa tudo e mostra o último valor de cada série."""
    d = coleta()
    for k, s in d.items():
        if k == "fontes":
            continue
        print(f"{k:14s} {len(s):5d} obs  {s.index.min():%Y-%m-%d} a {s.index.max():%Y-%m-%d}  "
              f"último {s.iloc[-1]:,.2f}  ({d['fontes'][k]})")


if __name__ == "__main__":
    main()

"""Definições de mercado: a projeção do QPM nas definições do Focus.

O QPM projeta médias trimestrais. O Focus pergunta outra coisa:

- **IPCA**: dezembro sobre dezembro. A tabela anual do QPM já é isso: o IPCA
  tri anualizado é a soma das variações mensais dessazonalizadas, e a
  variação em 4 trimestres do 4º tri é dezembro sobre dezembro
  (dessazonalizado; em 2006–2025, a diferença para o IPCA oficial foi de
  0,02 p.p. de raiz do erro quadrático médio).
- **Selic**: meta no fim do ano. Aproximada pela Selic efetiva média do 4º
  tri mais metade da variação do 3º para o 4º tri (o dezembro fica meio
  trimestre depois do meio do 4º tri) mais a diferença média entre meta e
  efetiva (`SPREAD_META`). Em 2006–2025: erro de 0,21 p.p. (RMSE), contra
  0,38 p.p. usando só a média do 4º tri.
- **Câmbio**: média da PTAX de dezembro (conceito do Focus desde 2021).
  Aproximada pela média do 4º tri mais um terço da variação do 3º para o 4º
  tri. Em 2006–2025: erro de R$ 0,086 (RMSE), contra R$ 0,095 usando só a
  média do 4º tri.
- **Médias anuais** de Selic e câmbio, para quem precisa delas.

Onde o dado já existe (anos fechados; no ano corrente, a meta Selic depois do
último Copom e a PTAX de dezembro), ele entra no lugar da estimativa (ADR 0079).

A mesma conta está em ``site/motor.js`` (`anualMercado`); o teste de paridade
garante que as duas dão o mesmo resultado.
"""
from __future__ import annotations

CONHECIDAS = ("pib", "selic_fim", "cambio_dez")
"""Colunas que o dado conhecido substitui."""

ALFA_SELIC = 0.5
"""Peso da variação do 3º para o 4º tri na Selic de fim de ano (meio trimestre)."""
SPREAD_META = 0.11
"""Meta Selic menos Selic efetiva em dezembro, média de 2006–2025, p.p."""
ALFA_CAMBIO = 1 / 3
"""Peso da variação do 3º para o 4º tri no câmbio de dezembro (um mês)."""


MESES_CHECAGEM = 3
"""A conta do IPCA que falta só aparece com até este número de meses por sair."""


def ipca_exigido(ipca, ano):
    """Inflação que uma projeção do IPCA do ano exige dos meses que faltam.

    Parameters
    ----------
    ipca : float or None
        Projeção de dezembro sobre dezembro, %.
    ano : dict or None
        ``ipca_ano`` de `qpm.dados.mercado_conhecido`: ``acumulado`` no ano (%),
        ``faltam`` (meses por sair), ``media`` e ``dp`` da inflação acumulada
        nesses mesmos meses nos dez anos anteriores (%).

    Returns
    -------
    dict or None
        ``exigido`` (% acumulado nos meses que faltam) e ``fora`` (se está a
        mais de um desvio-padrão da média). ``None`` se não faltar mês ou
        faltarem mais de `MESES_CHECAGEM`.
    """
    if ipca is None or not ano or not 1 <= ano["faltam"] <= MESES_CHECAGEM:
        return None
    x = 100 * ((1 + ipca / 100) / (1 + ano["acumulado"] / 100) - 1)
    return {"exigido": round(x, 2), "fora": abs(x - ano["media"]) > ano["dp"]}


def _r(v, d):
    return None if v is None else round(v, d)


def anual_mercado(trimestres, series, conhecido=None):
    """Tabela anual nas definições do Focus.

    Parameters
    ----------
    trimestres : list of str
        Trimestres (``"2026Q3"``), histórico e projeção juntos.
    series : dict of list
        ``D4L_CPI`` (IPCA 12 meses, %), ``RS`` (Selic efetiva, média do tri,
        % a.a.) e ``S`` (R$/US$, média do tri), alinhadas a `trimestres`.
    conhecido : dict, optional
        Por ano (texto), o que já se sabe nas mesmas definições: ``selic_fim``,
        ``cambio_dez`` e, nos anos fechados, ``pib`` (IBGE, % no ano). Substitui a
        estimativa (`qpm.dados.mercado_conhecido`, ADR 0079).

    Returns
    -------
    list of dict
        Uma linha por ano com os quatro trimestres: ``ipca`` (dezembro sobre
        dezembro, %), ``selic_fim`` (meta no fim do ano, % a.a.),
        ``cambio_dez`` (média de dezembro, R$/US$), ``selic_media`` (média do
        ano, % a.a.) e ``cambio_media`` (média do ano, R$/US$); mais ``pib`` onde for
        conhecido.
    """
    pos = {q: i for i, q in enumerate(trimestres)}
    anos = sorted({int(q[:4]) for q in trimestres})
    linhas = []
    for a in anos:
        qs = [f"{a}Q{k}" for k in range(1, 5)]
        if not all(q in pos for q in qs):
            continue
        i3, i4 = pos[qs[2]], pos[qs[3]]

        def val(k, i):
            v = series[k][i]
            return None if v is None else float(v)

        rs3, rs4, s3, s4 = val("RS", i3), val("RS", i4), val("S", i3), val("S", i4)
        rs = [val("RS", pos[q]) for q in qs]
        ss = [val("S", pos[q]) for q in qs]
        linha = {
            "ano": a,
            "ipca": _r(val("D4L_CPI", i4), 2),
            "selic_fim": _r(None if None in (rs3, rs4) else rs4 + ALFA_SELIC * (rs4 - rs3) + SPREAD_META, 2),
            "cambio_dez": _r(None if None in (s3, s4) else s4 + ALFA_CAMBIO * (s4 - s3), 3),
            "selic_media": _r(None if None in rs else sum(rs) / 4, 2),
            "cambio_media": _r(None if None in ss else sum(ss) / 4, 3),
        }
        linha.update({k: v for k, v in ((conhecido or {}).get(str(a)) or {}).items() if k in CONHECIDAS})
        linhas.append(linha)
    return linhas

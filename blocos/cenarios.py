"""Cenários para clientes: tabelas anuais no formato de cada cliente.

Junta, por ano, o que a projeção da casa (ou a base) já calcula: a tabela
anual do QPM, as definições de mercado e os outros blocos a jusante. Os
clientes e as linhas de cada um ficam em ``blocos/cenarios.toml``; mudar uma
tabela é mudar esse arquivo. Não faz conta nova nem volta para a projeção
(ADR 0055).
"""
from __future__ import annotations

import tomllib
from pathlib import Path

from fpas.formato import arredondar

CONFIG = Path(__file__).resolve().parent / "cenarios.toml"
"""Arquivo com os clientes e as linhas."""


def ler(caminho=CONFIG):
    """Clientes e linhas.

    Parameters
    ----------
    caminho : pathlib.Path, default `CONFIG`
        Arquivo TOML.

    Returns
    -------
    dict
        Cliente → ``{"nome", "descricao", "linhas"}``, com cada linha
        ``[rótulo, unidade, fonte, casas decimais]``.
    """
    return tomllib.loads(Path(caminho).read_text())


def _por_ano(lista):
    return {int(l["ano"]): l for l in (lista or []) if "ano" in l}


def fontes(anual, mercado, jus):
    """Tabelas anuais por fonte.

    Parameters
    ----------
    anual : list of dict
        Tabela anual do QPM (``ano``, ``pib``, ``ipca``...).
    mercado : list of dict
        Definições de mercado (``ipca``, ``selic_fim``, ``cambio_dez``...).
    jus : dict
        Saída de `blocos.jusante.calcular`.

    Returns
    -------
    dict
        Fonte → ano → linha.
    """
    out = {"anual": _por_ano(anual), "mercado": _por_ano(mercado), "pib_nominal": _por_ano(jus.get("pib_nominal"))}
    for k in ("trabalho", "demanda_oferta", "inflacao_grupos", "contas_fiscais", "juros_mercado", "contas_externas", "energia"):
        out[k] = _por_ano((jus.get(k) or {}).get("anual"))
    return out


def montar(anual, mercado, jus, anos, config=None):
    """Tabelas de todos os clientes.

    Parameters
    ----------
    anual, mercado, jus
        Ver `fontes`.
    anos : list of int
        Anos das colunas.
    config : dict, optional
        Saída de `ler` (padrão: o arquivo `CONFIG`).

    Returns
    -------
    dict
        Cliente → ``{"nome", "descricao", "anos", "linhas"}``, com cada linha
        ``{"rotulo", "unidade", "fonte", "decimais", "valores"}`` (um valor por
        ano, ``None`` onde a fonte não cobre o ano).
    """
    cfg = config or ler()
    F = fontes(anual, mercado, jus)
    out = {}
    for cli, c in cfg.items():
        lin = []
        for rot, unid, fonte, dec in c["linhas"]:
            bloco, chave = fonte.split(".", 1)
            vals = []
            for a in anos:
                v = F.get(bloco, {}).get(a, {}).get(chave)
                vals.append(None if v is None else arredondar(v, int(dec)))
            lin.append({"rotulo": rot, "unidade": unid, "fonte": fonte, "decimais": int(dec), "valores": vals})
        out[cli] = {"nome": c["nome"], "descricao": c.get("descricao", ""), "anos": list(anos), "linhas": lin}
    return out

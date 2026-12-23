"""Testes dos cenários para clientes (sem rede)."""
import pytest

from blocos import cenarios

FONTES = {
    "anual": {"pib", "ipca", "selic_4t", "cambio_4t", "hiato_medio"},
    "mercado": {"ipca", "selic_fim", "selic_media", "cambio_dez", "cambio_media"},
    "pib_nominal": {"real", "ipca_medio", "deflator", "nominal", "pib_nominal"},
    "trabalho": {"media", "t4"},
    "demanda_oferta": {"consumo", "governo", "fbcf", "exportacoes", "importacoes", "agro", "industria", "servicos"},
    "inflacao_grupos": {"alim", "ind", "serv", "adm", "livres"},
    "contas_fiscais": {"primario", "juros", "nominal", "divida", "meta_gc", "primario_rs", "receita_rs", "receita_var", "receita_pib", "liquida_rs", "liquida_var", "liquida_pib"},
    "juros_mercado": {"pre_1a", "pre_2a", "pre_5a"},
    "contas_externas": {"bc", "tc", "idp", "nfe", "tc_usd"},
    "energia": {"diesel", "otto", "carga", "diesel_nivel", "otto_nivel", "carga_nivel", "gasolina_ipca", "diesel_ipca", "glp_ipca"},
}


def test_configuracao_usa_fontes_que_existem():
    cfg = cenarios.ler()
    assert {"energia", "varejo", "credito"} <= set(cfg)
    for c in cfg.values():
        for rot, unid, fonte, dec in c["linhas"]:
            bloco, chave = fonte.split(".", 1)
            assert chave in FONTES[bloco], fonte
            assert isinstance(dec, int) and rot and unid


def test_montar():
    anual = [{"ano": 2027, "pib": 2.0}]
    mercado = [{"ano": 2027, "ipca": 4.0, "selic_fim": 11.0}]
    jus = {"trabalho": {"anual": [{"ano": 2027, "media": 6.1234}]}, "pib_nominal": [{"ano": 2027, "nominal": 6.5}]}
    cfg = {"x": {"nome": "X", "linhas": [["PIB", "%", "anual.pib", 1], ["Desemprego", "%", "trabalho.media", 1],
                                         ["Prefixado", "%", "juros_mercado.pre_1a", 2], ["Nominal", "%", "pib_nominal.nominal", 1]]}}
    r = cenarios.montar(anual, mercado, jus, [2027, 2028], cfg)["x"]
    assert r["anos"] == [2027, 2028]
    v = {l["rotulo"]: l["valores"] for l in r["linhas"]}
    assert v["PIB"] == [2.0, None] and v["Desemprego"] == [6.1, None] and v["Prefixado"] == [None, None]
    assert v["Nominal"][0] == pytest.approx(6.5)

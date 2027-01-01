"""Coleta dos dados públicos e montagem da base trimestral do QPM.

Fontes: BCB (SGS), IBGE (SIDRA) e FRED (St. Louis Fed). Só dados públicos.
A coleta genérica (novas tentativas, cópia local) está em `fpas.dados`;
aqui ficam as séries do QPM e a montagem da base.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from fpas.dados import CACHE, NAVEGADOR, OLINDA, _get, fred, sgs  # noqa: F401  (coleta comum do FPAS)
from fpas.dados import SerieIncompleta, conferir
from fpas.dados import ler_cache as _ler_cache
from fpas.dados import olinda as _olinda
from fpas.dados import preencher_cpi_eua
from fpas.dados import serie_sgs, tabela_sidra
from fpas.dados import salvar_cache as _salvar_cache

from . import fatores
from . import modelo as M

INICIO = "2004Q1"

SGS = {
    "pib_dessaz": 22109,   # PIB, índice encadeado dessazonalizado (tri)
    "ipca": 433,           # IPCA, variação mensal (%)
    "selic": 4189,         # Selic acumulada no mês, anualizada base 252 (% a.a.)
    "ptax": 3698,          # Câmbio R$/US$, venda, média do mês
    # Grupos do IPCA (classificação do BCB), variação mensal (%)
    "ipca_alim": 27864,    # alimentação no domicílio
    "ipca_ind": 27863,     # bens industriais
    "ipca_serv": 10844,    # serviços
    "ipca_adm": 4449,      # administrados
    # Mercado de trabalho e capacidade (filtro multivariado)
    "desemp_pnad": 24369,  # taxa de desocupação, PNAD Contínua (trimestre móvel, sem ajuste), desde 2012
    "desemp_pme": 10777,   # taxa de desocupação, PME (dessazonalizada), 2002–2016
    "nuci": 28561,         # utilização da capacidade instalada, ind. de transformação, dessazonalizada
    # Fiscal (bloco fiscal, desde a 1.10.0)
    "nfsp_primario": 5793, # NFSP primária do setor público consolidado, 12 meses, % do PIB (+ = déficit)
    "dbgg": 13762,         # dívida bruta do governo geral, % do PIB (fim do mês)
    "spread": 20783,       # spread médio das operações de crédito, total, p.p. (mensal, desde 2011)
}
URL_BRENT = "https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls"
"""Brent spot diário (EIA, US$/barril)."""


def brent_diario(com_fonte=False):
    """Brent spot diário da EIA, com cópia local em ``dados/cache/brent_eia.csv``.

    Parameters
    ----------
    com_fonte : bool, default False
        Devolver também a fonte efetiva.

    Returns
    -------
    pandas.Series
        Diária, US$/barril (e a fonte, com `com_fonte`).
    """
    import io

    from fpas.dados import baixar as _baixar
    from fpas.dados import com_copia

    def _ler():
        d = pd.read_excel(io.BytesIO(_baixar(URL_BRENT, timeout=120)), sheet_name="Data 1", skiprows=2,
                          engine="calamine")
        d.columns = ["data", "valor"]
        return d.dropna().set_index("data")["valor"].astype(float)
    s, f = com_copia("brent_eia", _ler, "EIA, Brent spot (RBRTE)")
    return (s, f) if com_fonte else s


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


HORIZONTE_META = 3  # meta percebida: mediana do Focus para o IPCA de 3 anos-calendário à frente


def focus_anual():
    """Medianas diárias do Focus para o IPCA anual (API Olinda do BCB).

    Returns
    -------
    pandas.DataFrame
        Colunas ``Data`` (dia do boletim), ``DataReferencia`` (ano-calendário,
        int) e ``Mediana`` (IPCA do ano, %), ordenadas por data.
    """
    d = _olinda("ExpectativasMercadoAnuais", "Indicador eq 'IPCA' and baseCalculo eq 0",
                "Data,DataReferencia,Mediana")
    d["Data"] = pd.to_datetime(d["Data"])
    d["DataReferencia"] = d["DataReferencia"].astype(int)
    return d.sort_values("Data").reset_index(drop=True)


def focus_12m():
    """Mediana suavizada do Focus para o IPCA dos próximos 12 meses, média mensal.

    Returns
    -------
    pandas.Series
        Mensal (início do mês), %.
    """
    d = _olinda("ExpectativasMercadoInflacao12Meses", "Indicador eq 'IPCA' and Suavizada eq 'S' and baseCalculo eq 0",
                "Data,Mediana")
    s = d.assign(Data=pd.to_datetime(d["Data"])).set_index("Data")["Mediana"].sort_index()
    out = s.resample("MS").mean().dropna()
    out.name = "valor"
    out.index.name = "data"
    return out


def meta_percebida(fa: pd.DataFrame) -> pd.Series:
    """Meta percebida trimestral a partir do Focus.

    Média, no trimestre, da mediana do Focus para o IPCA de `HORIZONTE_META`
    anos-calendário à frente (3 anos). Entra no QPM como ``D4L_CPI_TAR``.

    Parameters
    ----------
    fa : pandas.DataFrame
        Saída de `focus_anual`.

    Returns
    -------
    pandas.Series
        Meta percebida, % a.a. comum, trimestral (índice ``PeriodIndex``).
    """
    h = fa["DataReferencia"] - fa["Data"].dt.year
    s = fa[h == HORIZONTE_META].set_index("Data")["Mediana"]
    return s.groupby(s.index.to_period("Q")).mean()


def ipca_dessaz_sidra():
    """IPCA dessazonalizado do IBGE (SIDRA, tabela 118).

    Returns
    -------
    pandas.Series
        Variação mensal dessazonalizada, %, indexada pelo primeiro dia do mês.
    """
    url = "https://apisidra.ibge.gov.br/values/t/118/n1/all/v/all/p/all"
    linhas = json.loads(_get(url))
    cab, dados = linhas[0], linhas[1:]
    chave = {v: k for k, v in cab.items()}
    k_var, k_per, k_val = chave["Variável"], chave["Mês (Código)"], chave["Valor"]
    sel = [l for l in dados if "mensal" in l[k_var].lower()]
    idx = pd.to_datetime([l[k_per] for l in sel], format="%Y%m")
    val = pd.to_numeric(pd.Series([l[k_val] for l in sel]), errors="coerce").values
    return pd.Series(val, index=idx).dropna().sort_index()


def fatores_sazonais(m: pd.Series, anos=10) -> pd.Series:
    """Fatores sazonais aditivos por mês do ano.

    Desvio da série em relação à média móvel centrada de 12 meses (2×12),
    média por mês nos últimos `anos` anos, normalizada para somar zero.

    Parameters
    ----------
    m : pandas.Series
        Série mensal de variações, % (por exemplo, a variação mensal do núcleo).
    anos : int, default 10
        Janela, em anos, para estimar os fatores.

    Returns
    -------
    pandas.Series
        Fator de cada mês (índice 1 a 12), em p.p. da variação mensal.
    """
    mm = m.rolling(13, center=True).apply(
        lambda x: (x[0] / 2 + x[1:-1].sum() + x[-1] / 2) / 12, raw=True)
    dev = (m - mm).dropna()
    dev = dev[dev.index >= dev.index.max() - pd.DateOffset(years=anos)]
    f = dev.groupby(dev.index.month).mean()
    return f - f.mean()


def desemprego_sidra():
    """Taxa de desocupação da PNAD Contínua (IBGE SIDRA, tabela 6381).

    Fonte primária do desemprego; o SGS 24369 é a reserva.

    Returns
    -------
    pandas.Series
        Taxa de desocupação, %, mensal (trimestre móvel terminado no mês), sem
        ajuste sazonal.
    """
    linhas = json.loads(_get("https://apisidra.ibge.gov.br/values/t/6381/n1/all/v/4099/p/all", timeout=90))
    cab, dados_ = linhas[0], linhas[1:]
    chave = {v: k for k, v in cab.items()}
    k_per = next(chave[c] for c in chave if "Trimestre Móvel (Código)" in c or "(Código)" in c and "Trimestre" in c)
    k_val = chave["Valor"]
    idx = pd.to_datetime([l[k_per] for l in dados_], format="%Y%m")
    val = pd.to_numeric(pd.Series([l[k_val] for l in dados_]), errors="coerce").values
    return pd.Series(val, index=idx).dropna().sort_index()


def dessazonalizar(m: pd.Series, anos=10):
    """Remove a sazonalidade de uma série mensal com `fatores_sazonais`.

    Parameters
    ----------
    m : pandas.Series
        Série mensal (variação em % ou taxa em %).
    anos : int, default 10
        Janela para estimar os fatores.

    Returns
    -------
    pandas.Series
        Série mensal dessazonalizada, na mesma unidade de `m`.
    """
    return m - m.index.month.map(fatores_sazonais(m, anos)).values


def composto(series: dict, grupos) -> pd.Series:
    """Variação mensal de um agregado de grupos do IPCA.

    Média ponderada com os pesos fixos de `modelo.PESOS_GRUPOS`. Núcleo =
    industriais + serviços; não-núcleo = alimentação no domicílio +
    administrados.

    Parameters
    ----------
    series : dict of pandas.Series
        Variação mensal (%) de cada grupo, com chaves ``alim``, ``ind``,
        ``serv`` e ``adm``.
    grupos : list of str
        Grupos do agregado.

    Returns
    -------
    pandas.Series
        Variação mensal do agregado, %, sem ajuste sazonal, só nos meses em que
        todos os grupos têm dado.
    """
    from .modelo import PESOS_GRUPOS
    w = pd.Series({g: PESOS_GRUPOS[g] for g in grupos})
    df = pd.DataFrame({g: series[g] for g in grupos}).dropna()
    return (df * w).sum(axis=1) / w.sum()


def grupos_ipca(bruto) -> dict:
    """Separa os grupos do IPCA das séries brutas.

    Parameters
    ----------
    bruto : dict of pandas.Series
        Saída de `baixar`.

    Returns
    -------
    dict of pandas.Series
        Variação mensal (%) de ``alim``, ``ind``, ``serv`` e ``adm``, quando
        disponíveis.
    """
    return {g: bruto[f"ipca_{g}"] for g in ["alim", "ind", "serv", "adm"] if f"ipca_{g}" in bruto}


def _tri(s: pd.Series, como="media", completos=True):
    """Agrega série mensal para trimestral, descartando trimestres incompletos."""
    q = s.index.to_period("Q")
    g = s.groupby(q)
    out = g.mean() if como == "media" else g.apply(como)
    if completos:
        out = out[g.count() == 3]
    return out


def baixar():
    """Baixa todas as séries usadas pelo QPM.

    Se uma fonte falhar, usa a última cópia em ``dados/cache/`` e registra isso
    nos metadados (o painel mostra o aviso). Desemprego, PME e utilização da
    capacidade, capital e ocupados são opcionais: sem eles o filtro só perde informação.

    Returns
    -------
    bruto : dict
        Séries brutas, cada uma na unidade e frequência da fonte (BCB SGS
        mensal ou trimestral, IBGE SIDRA mensal, FRED mensal ou trimestral) e o
        Focus anual (`focus_anual`).
    meta : dict
        ``{"fontes": {nome: descrição}}``, com a fonte efetiva de cada série e
        eventuais falhas.

    Raises
    ------
    Exception
        Se uma série obrigatória falhar e não houver cópia local.
    """
    bruto, meta = {}, {"fontes": {}}
    OPCIONAIS = {"desemp_pnad", "desemp_pme", "nuci", "nfsp_primario", "dbgg", "spread"}  # sem elas, o filtro só perde informação
    for nome, cod in SGS.items():
        try:
            if nome == "desemp_pnad":
                try:
                    bruto[nome] = desemprego_sidra()
                    _salvar_cache(nome, bruto[nome])
                    meta["fontes"][nome] = "IBGE SIDRA 6381 (PNAD Contínua)"
                    continue
                except Exception:  # noqa: BLE001
                    pass
            bruto[nome] = sgs(cod)
            _salvar_cache(nome, bruto[nome])
            meta["fontes"][nome] = f"BCB SGS {cod}"
        except Exception as e:  # noqa: BLE001
            c = _ler_cache(nome)
            if c is None:
                if nome in OPCIONAIS:
                    meta["fontes"][nome] = f"BCB SGS {cod} indisponível, sem cópia local: {e}"
                    continue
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
    # Focus de longo prazo, para a meta percebida
    try:
        bruto["focus_anual"] = focus_anual()
        f = CACHE / "focus_anual.csv"
        conferir("Focus anual", bruto["focus_anual"]["Data"].unique(),
                 pd.read_csv(f, usecols=["Data"], parse_dates=["Data"])["Data"].unique() if f.exists() else None)
        CACHE.mkdir(parents=True, exist_ok=True)
        bruto["focus_anual"].to_csv(CACHE / "focus_anual.csv", index=False)
        meta["fontes"]["focus_anual"] = "BCB Focus, IPCA anual (Olinda)"
    except Exception as e:  # noqa: BLE001
        f = CACHE / "focus_anual.csv"
        if f.exists():
            c = pd.read_csv(f, parse_dates=["Data"])
            bruto["focus_anual"] = c
            meta["fontes"]["focus_anual"] = f"BCB Focus, IPCA anual, cópia local até {c['Data'].max():%d/%m/%Y} (download falhou: {e})"
        else:
            meta["fontes"]["focus_anual"] = f"BCB Focus indisponível; meta percebida = meta do CMN: {e}"

    # Focus 12 meses, observado no filtro (expectativa de inflação)
    try:
        bruto["focus12"] = focus_12m()
        _salvar_cache("focus12", bruto["focus12"])
        meta["fontes"]["focus12"] = "BCB Focus, IPCA 12 meses à frente (Olinda)"
    except Exception as e:  # noqa: BLE001
        c = _ler_cache("focus12")
        if c is not None:
            bruto["focus12"] = c
            meta["fontes"]["focus12"] = f"BCB Focus 12 meses, cópia local até {c.index.max():%m/%Y} (download falhou: {e})"
        else:
            meta["fontes"]["focus12"] = f"BCB Focus 12 meses indisponível: {e}"

    # Petróleo (desde a 1.25.0, ADR 0056): Brent diário da EIA
    try:
        bruto["brent"], meta["fontes"]["brent"] = brent_diario(com_fonte=True)
    except Exception as e:  # noqa: BLE001 - sem petróleo o filtro segue (observável ausente)
        meta["fontes"]["brent"] = f"EIA Brent indisponível: {e}"

    # O que já se sabe nas definições de mercado (`mercado_conhecido`, ADR 0079); fora do filtro
    for nome, cod in (("meta_selic", 432), ("ptax_dia", 1)):
        try:
            bruto[nome], meta["fontes"][nome] = serie_sgs(cod, "01/01/2018")
        except Exception as e:  # noqa: BLE001
            meta["fontes"][nome] = f"BCB SGS {cod} indisponível: {e}"
    try:
        t, meta["fontes"]["pib_volume"] = tabela_sidra("pib_volume", 1620, 583, 11255, [90707])
        t = t.dropna(subset=["valor"])
        p = t["periodo"].astype(str)
        bruto["pib_volume"] = pd.Series(t["valor"].astype(float).to_numpy(),
                                        index=pd.PeriodIndex(p.str[:4] + "Q" + p.str[-1], freq="Q"))
    except Exception as e:  # noqa: BLE001
        meta["fontes"]["pib_volume"] = f"IBGE SIDRA 1620 indisponível: {e}"
    try:
        t, meta["fontes"]["pib_ano"] = tabela_sidra("pib_ano", 5932, 6563, 11255, [90707])
        t = t[t["periodo"].astype(str).str.endswith("04")].dropna(subset=["valor"])
        bruto["pib_ano"] = pd.Series(t["valor"].astype(float).to_numpy(), index=t["periodo"].astype(str).str[:4].astype(int))
    except Exception as e:  # noqa: BLE001
        meta["fontes"]["pib_ano"] = f"IBGE SIDRA 5932 indisponível: {e}"

    # Capital e ocupados, para a função de produção (ADR 0084)
    try:
        fp, fontes = fatores.baixar()
        bruto.update({f"fator_{k}": s for k, s in fp.items()})
        meta["fontes"].update({f"fator_{k.lower()}": v for k, v in fontes.items()})
    except Exception as e:  # noqa: BLE001 - sem eles, o filtro só perde informação
        meta["fontes"]["fator"] = f"capital e ocupados indisponíveis: {e}"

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
            if not isinstance(e, SerieIncompleta):
                fred_fora = fred_fora or f"FRED sem resposta ({e})"
            c = _ler_cache(nome)
            if c is not None:
                bruto[nome] = c
                meta["fontes"][nome] = f"FRED {cod}, cópia local até {c.index.max():%m/%Y} (download falhou: {e})"
            else:
                meta["fontes"][nome] = f"FRED {cod} indisponível: {e}"
    return bruto, meta


def _periodos(s: pd.Series) -> pd.Series:
    """Cópia de uma série trimestral com índice ``PeriodIndex``."""
    s = s.copy()
    if not isinstance(s.index, pd.PeriodIndex):
        s.index = s.index.to_period("Q")
    return s


def montar(bruto, fim=None):
    """Base trimestral nas unidades do modelo.

    Agrega as séries mensais por trimestre (só trimestres completos) e converte
    para as unidades do QPM. A amostra começa em `INICIO` (2004T1).

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`. Não é alterado.
    fim : pandas.Period, optional
        Último trimestre da base. Padrão: o último com PIB divulgado. Um `fim`
        posterior deixa em branco o que ainda não fechou o trimestre (usado por
        `borda`).

    Returns
    -------
    pandas.DataFrame
        Índice trimestral (``PeriodIndex``, nome ``trimestre``) e colunas:

        - ``L_GDP``: PIB dessazonalizado, 100·log, base 2004T1 = 0;
        - ``DLA_CPI``, ``DLA_CPIX``: IPCA cheio (IBGE) e núcleo dessazonalizados,
          variação trimestral anualizada contínua (400·Δlog), % a.a.;
        - ``D4L_CPI_TAR``: meta percebida, % a.a. contínua;
          ``D4L_CPI_META``: meta do CMN do ano, % a.a. contínua; ``META_CMN``
          e ``META_PERCEBIDA`` em % a.a. comum, para referência;
        - ``RS``: Selic, média do trimestre, % a.a. contínua; ``RS_RW``: fed
          funds, idem;
        - ``L_Z``: câmbio real bilateral (PTAX × CPI EUA / IPCA), 100·log, base
          2004T1 = 0; ``PTAX``: R$/US$, média do trimestre;
        - ``L_GDP_RW_GAP``: hiato dos EUA (PIB / potencial do CBO), %;
          ``DLA_CPI_RW``: CPI dos EUA, 400·Δlog, % a.a. (mês sem divulgação
          preenchido por `fpas.dados.preencher_cpi_eua`);
        - ``UNR``: desocupação, %; ``NUCI``: utilização da capacidade, %
          (trimestre fechado);
        - ``DLA_CAP``: crescimento do estoque de capital, 400·Δlog, % a.a.;
          ``L_FT``: força de trabalho, 100·log de mil pessoas, desde 2012
          (`qpm.fatores`);
        - ``PRIM_T``: resultado primário do setor público consolidado em 12
          meses, % do PIB (+ = superávit), no fim do trimestre; ``DIV``: dívida
          bruta do governo geral, % do PIB, no fim do trimestre;
        - ``E12``: Focus para o IPCA dos próximos 12 meses, média do trimestre,
          % a.a. contínua;
        - ``BRENT``: Brent spot (EIA), média do trimestre, US$/barril;
          ``L_POIL``: 100·log do Brent (desde a 1.25.0).
    """
    def taxa(x):  # % comum -> 100*log(1+x/100)
        return 100 * np.log1p(x / 100)

    pib = _periodos(bruto["pib_dessaz"])
    base = pd.DataFrame(index=pd.period_range(INICIO, fim or pib.index.max(), freq="Q"))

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
    base["D4L_CPI_META"] = taxa(meta_cmn)

    # Núcleo (industriais + serviços), dessazonalizado pelo pipeline
    nuc = dessazonalizar(composto(grupos_ipca(bruto), M.NUCLEO))
    base["DLA_CPIX"] = 400 * np.log(_tri(1 + nuc / 100, lambda x: x.prod()))
    base["RS"] = taxa(_tri(bruto["selic"]))

    # Câmbio real bilateral R$/US$: PTAX * CPI EUA / IPCA
    p_br = (1 + bruto["ipca"] / 100).cumprod()
    ptax = bruto["ptax"]
    us_cpi = preencher_cpi_eua(bruto["us_cpi"]) if "us_cpi" in bruto else None  # mês sem divulgação (ADR 0082)
    if us_cpi is not None:
        z = (ptax * us_cpi.reindex(ptax.index) / p_br.reindex(ptax.index)).dropna()
        z = _tri(z)
        base["L_Z"] = 100 * np.log(z / z[INICIO])
    else:
        base["L_Z"] = np.nan
    base["PTAX"] = _tri(ptax)

    if "us_pib" in bruto and "us_pot" in bruto:
        up = _periodos(bruto["us_pib"])
        pot = _periodos(bruto["us_pot"])
        base["L_GDP_RW_GAP"] = 100 * np.log(up / pot.reindex(up.index))
    else:
        base["L_GDP_RW_GAP"] = np.nan
    if us_cpi is not None:
        # trimestre incompleto fica em branco, e a variação não o atravessa
        cq = _tri(us_cpi)
        cq = cq.reindex(pd.period_range(cq.index[0], cq.index[-1], freq="Q"))
        base["DLA_CPI_RW"] = 400 * np.log(cq / cq.shift(1))
    else:
        base["DLA_CPI_RW"] = np.nan
    if "us_ff" in bruto:
        base["RS_RW"] = taxa(_tri(bruto["us_ff"]))
    else:
        base["RS_RW"] = np.nan
    # Petróleo: Brent, média do trimestre (US$/barril) e 100·log (desde a 1.25.0)
    if "brent" in bruto:
        bm = bruto["brent"].resample("MS").mean()
        base["BRENT"] = _tri(bm)
        base["L_POIL"] = 100 * np.log(base["BRENT"])
    else:
        base["BRENT"] = np.nan
        base["L_POIL"] = np.nan

    tc = trabalho_capacidade(bruto)
    base["UNR"] = tc["UNR"]
    base["NUCI"] = tc["NUCI"]
    # Capital e força de trabalho, para a função de produção (ADR 0084)
    fp = {k[6:]: bruto[k] for k in bruto if k.startswith("fator_")}
    if {"fbcf", "pib", "ocupados"} <= set(fp) and tc["UNR"].notna().any():
        fp = fatores.observaveis(fp, tc["UNR"])
        base["DLA_CAP"], base["L_FT"] = fp["DLA_CAP"], fp["L_FT"]
    else:
        base["DLA_CAP"] = base["L_FT"] = np.nan

    # Fiscal e expectativas (desde a 1.10.0): fim do trimestre e média do trimestre
    def fim_tri(s):
        s = s.dropna(); g = s.groupby(s.index.to_period("Q"))
        return g.last()[g.count() == 3]
    base["PRIM_T"] = -fim_tri(bruto["nfsp_primario"]) if "nfsp_primario" in bruto else np.nan
    base["DIV"] = fim_tri(bruto["dbgg"]) if "dbgg" in bruto else np.nan
    base["SPR"] = _tri(bruto["spread"]) if "spread" in bruto else np.nan
    base["E12"] = taxa(_tri(bruto["focus12"])) if "focus12" in bruto else np.nan

    base = base.loc[INICIO:]
    base.index.name = "trimestre"
    return base


OBS_PARCIAIS = ["RS", "L_S", "E12", "D4L_CPI_TAR", "L_POIL"]
"""Observáveis que entram no filtro mesmo com o trimestre incompleto (borda
irregular): Selic, câmbio nominal, as duas expectativas do Focus e o Brent, pela
média dos meses (ou dias) já divulgados; no câmbio, os dias que faltam repetem a
última cotação (ADR 0080). As demais só entram com o trimestre fechado (ADR 0043;
Brent, ADR 0077)."""


def ptax_mensal(bruto):
    """PTAX média mensal, com o trimestre em curso completado (ADR 0080).

    Os dias que faltam até o fim do trimestre repetem a última cotação: de 2004
    a 2026, o erro da média do trimestre caiu de 2,9% para 1,6% no segundo mês e
    de 1,6% para 0,5% no terceiro (`analises.teste_pib_anual_ptax`).

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`: ``ptax`` (média mensal, R$/US$) e, se houver,
        ``ptax_dia`` (diária). Não é alterado.

    Returns
    -------
    serie : pandas.Series
        Média mensal, R$/US$. Sem PTAX diária mais nova que a mensal, só os
        meses fechados.
    ate : pandas.Timestamp or None
        Data da última cotação, se houver mês completado.
    """
    s, dia = bruto["ptax"].dropna(), bruto.get("ptax_dia")
    if dia is None or not len(dia.dropna()):
        return s, None
    dia = dia.dropna()
    ate = dia.index[-1]
    novo = dia[dia.index >= s.index[-1] + pd.offsets.MonthBegin(1)]
    if not len(novo):
        return s, None
    falta = pd.bdate_range(ate + pd.Timedelta(days=1), ate.to_period("Q").end_time.normalize())
    novo = pd.concat([novo, pd.Series(float(dia.iloc[-1]), index=falta)])
    return pd.concat([s, novo.resample("MS").mean().dropna()]), (ate if len(falta) else None)


def borda(bruto, ultimo):
    """Dados já divulgados dos trimestres seguintes ao último com PIB.

    É a borda irregular do filtro (ADR 0043). Para cada trimestre depois de
    `ultimo` até o do dado mensal mais recente:

    - toda observável cujo trimestre já fechou entra como no histórico
      (`montar`): IPCA cheio e núcleo, câmbio real, fiscal, spread, EUA;
    - Selic (``RS``), câmbio nominal (``L_S``, da PTAX), Focus 12 meses
      (``E12``), meta percebida (``D4L_CPI_TAR``) e Brent (``L_POIL``) entram também com o
      trimestre incompleto, pela média do que já saiu (`OBS_PARCIAIS`);
    - a meta do CMN (``D4L_CPI_META``) entra sempre: é conhecida de antemão;
    - o PIB e os meses avulsos do IPCA não entram: o curto prazo da inflação e
      da atividade continua com os satélites (ADR 0007).

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`. Não é alterado.
    ultimo : pandas.Period
        Último trimestre da base (`montar`).

    Returns
    -------
    observado : pandas.DataFrame
        Uma linha por trimestre da borda (``PeriodIndex``), colunas
        `modelo.OBSERVAVEIS` mais ``L_S`` (100·log da PTAX média, R$/US$), nas
        unidades do modelo, com NaN onde não há dado. Vazio se não houver
        trimestre novo.
    meses : dict
        Por trimestre (``"2026Q4"``), os meses usados de cada série parcial
        (``"selic"``, ``"ptax"``, ``"focus12"``, ``"brent"``, ``"focus_anual"``, em
        ``"MM/AAAA"``; o último mês pode estar em curso) e a lista
        ``"completos"`` das demais observáveis com o trimestre fechado.
        ``"ptax_ate"`` traz a data da última cotação quando o câmbio do
        trimestre foi completado com ela (`ptax_mensal`).
    """
    def taxa(x):
        return 100 * np.log1p(x / 100)

    cols = list(M.OBSERVAVEIS) + ["L_S"]
    mensais = {k: bruto[k].dropna() for k in ("selic", "ptax", "focus12") if k in bruto}
    datas = [s.index.max() for s in mensais.values() if len(s)]
    if "focus_anual" in bruto and len(bruto["focus_anual"]):
        datas.append(bruto["focus_anual"]["Data"].max())
    if not datas:
        return pd.DataFrame(columns=cols, dtype=float), {}
    if "brent" in bruto:
        # médias mensais, como em `montar`; o mês em curso entra com os dias que já saíram
        mensais["brent"] = bruto["brent"].dropna().resample("MS").mean().dropna()
    ptax_ate = None
    if "ptax" in mensais:
        mensais["ptax"], ptax_ate = ptax_mensal(bruto)
    fim = pd.Period(max(datas), freq="Q")
    if fim <= ultimo:
        return pd.DataFrame(columns=cols, dtype=float), {}

    q = montar(bruto, fim=fim).loc[ultimo + 1:]
    obs = q.reindex(columns=cols).astype(float)
    obs["L_GDP"] = np.nan
    completos = {str(t): [c for c in M.OBSERVAVEIS
                          if c not in OBS_PARCIAIS + ["D4L_CPI_META"] and np.isfinite(obs.loc[t, c])]
                 for t in obs.index}
    # Meta percebida só do Focus (sem a meta do CMN como reserva)
    obs["D4L_CPI_TAR"] = np.nan
    obs["L_POIL"] = np.nan          # `montar` dá o trimestre por fechado no primeiro dia do terceiro mês
    if "focus_anual" in bruto:
        obs["D4L_CPI_TAR"] = taxa(meta_percebida(bruto["focus_anual"]).reindex(obs.index))
    # Séries parciais: média do que já saiu no trimestre
    parciais = {"RS": ("selic", taxa), "E12": ("focus12", taxa), "L_S": ("ptax", lambda x: 100 * np.log(x)),
                "L_POIL": ("brent", lambda x: 100 * np.log(x))}
    meses = {str(t): {"completos": completos[str(t)]} for t in obs.index}
    for col, (nome, f) in parciais.items():
        if nome not in mensais:
            continue
        s = mensais[nome]
        s = s[s.index.to_period("Q") > ultimo]
        media = _tri(s, completos=False)
        for t in obs.index:
            if t in media.index:
                obs.loc[t, col] = f(media[t])
                meses[str(t)][nome] = [d.strftime("%m/%Y") for d in s.index if d.to_period("Q") == t
                                       and not (nome == "ptax" and ptax_ate is not None and d > ptax_ate)]
                if nome == "ptax" and ptax_ate is not None and ptax_ate.to_period("Q") == t:
                    meses[str(t)]["ptax_ate"] = f"{ptax_ate:%Y-%m-%d}"
    if "focus_anual" in bruto:
        fa = bruto["focus_anual"]
        for t in obs.index:
            d = fa["Data"][fa["Data"].dt.to_period("Q") == t]
            if len(d):
                meses[str(t)]["focus_anual"] = sorted({x.strftime("%m/%Y") for x in d})
    obs = obs.dropna(how="all")
    meses = {k: v for k, v in meses.items() if k in {str(t) for t in obs.index}}
    obs.index.name = "trimestre"
    return obs, meses


def trabalho_capacidade(bruto) -> pd.DataFrame:
    """Desemprego e utilização da capacidade, trimestrais.

    Desemprego: PNAD Contínua dessazonalizada pelo pipeline, no mês de fim de
    cada trimestre; antes de 2012, PME emendada pela regressão na sobreposição
    2012–2016. Utilização da capacidade: média do trimestre da série
    dessazonalizada do BCB.

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`.

    Returns
    -------
    pandas.DataFrame
        Colunas ``UNR`` (taxa de desocupação, %) e ``NUCI`` (utilização da
        capacidade instalada, %), trimestrais.
    """
    out = {}
    if "desemp_pnad" in bruto:
        pn = dessazonalizar(bruto["desemp_pnad"])
        uq = pn[pn.index.month % 3 == 0]
        uq.index = uq.index.to_period("Q")
        if "desemp_pme" in bruto:
            pme = bruto["desemp_pme"]
            pq = pme.groupby(pme.index.to_period("Q")).mean()
            j = pd.concat([uq.rename("pnad"), pq.rename("pme")], axis=1).dropna()
            if len(j) >= 8:
                b1, b0 = np.polyfit(j["pme"], j["pnad"], 1)
                uq = uq.combine_first(b0 + b1 * pq)
        out["UNR"] = uq
    if "nuci" in bruto:
        n = bruto["nuci"]
        out["NUCI"] = _tri(n)
    return pd.DataFrame(out).reindex(columns=["UNR", "NUCI"])


def parcial(bruto, ultimo):
    """Meses já divulgados do trimestre seguinte ao último da base.

    Ajudam o analista a decidir os tunes do trimestre corrente; o painel mostra
    esses valores, mas eles não entram sozinhos na projeção.

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`.
    ultimo : pandas.Period
        Último trimestre da base.

    Returns
    -------
    dict
        ``{"trimestre": str, "series": {...}}`` com Selic (% a.a., média dos
        meses), câmbio (R$/US$, média dos meses) e IPCA (variação mensal, %, mês
        a mês).
    """
    alvo = ultimo + 1
    out = {"trimestre": str(alvo), "series": {}}
    for nome, rot, como in [("selic", "Selic (% a.a.)", "media"),
                            ("ptax", "Câmbio R$/US$", "media"),
                            ("ipca", "IPCA no mês (%)", "lista")]:
        s, ate = ptax_mensal(bruto) if nome == "ptax" else (bruto[nome], None)
        s = s[s.index.to_period("Q") >= alvo]
        if s.empty:
            continue
        meses = [d.strftime("%m/%Y") for d in s.index if ate is None or d <= ate]
        if como == "media":
            out["series"][nome] = {"rotulo": rot, "valor": round(float(s.mean()), 4), "meses": meses}
            if ate is not None:
                out["series"][nome]["ate"] = f"{ate:%Y-%m-%d}"
        else:
            out["series"][nome] = {"rotulo": rot, "valores": [round(float(v), 2) for v in s], "meses": meses}
    return out


def mercado_conhecido(bruto, desde=2019) -> dict:
    """O que já se sabe nas definições de mercado, por ano (ADR 0079).

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`: usa ``meta_selic`` (diária, % a.a.), ``ptax_dia``
        (diária, R$/US$), ``pib_ano`` (IBGE, % no ano) e ``ipca`` (mensal, %).
        O que faltar fica de fora.
    desde : int, default 2019
        Primeiro ano.

    Returns
    -------
    dict
        ``anos``: ano (texto) → ``selic_fim`` (meta em 31/12, % a.a.; no ano
        corrente, só depois do último Copom, quando a série do BCB já vai até o
        fim do ano), ``cambio_dez`` (PTAX média de dezembro, R$/US$; com o mês em
        curso, os dias que faltam repetem a última cotação, e ``cambio_ate`` traz
        a data dela) e ``pib`` (%, anos fechados). ``ipca_ano``: ``ano``,
        ``acumulado`` (%), ``ultimo`` (mês), ``faltam`` (meses) e ``media`` e
        ``dp`` do acumulado nesses meses nos dez anos anteriores (%).
    """
    anos = {}

    def por(ano, chave, valor):
        if ano >= desde:
            anos.setdefault(str(ano), {})[chave] = valor

    meta = bruto.get("meta_selic")
    if meta is not None:
        for d, v in meta[(meta.index.month == 12) & (meta.index.day == 31)].items():
            por(d.year, "selic_fim", round(float(v), 2))
    ptax = bruto.get("ptax_dia")
    if ptax is not None:
        dez = ptax.dropna()
        dez = dez[dez.index.month == 12]
        for a, s in dez.groupby(dez.index.year):
            faltam = 0
            if s.index[-1] == ptax.dropna().index[-1]:     # mês em curso
                faltam = len(pd.bdate_range(s.index[-1] + pd.Timedelta(days=1), f"{a}-12-31"))
                if faltam:
                    por(a, "cambio_ate", f"{s.index[-1]:%Y-%m-%d}")
            por(a, "cambio_dez", round(float((s.sum() + faltam * s.iloc[-1]) / (len(s) + faltam)), 3))
    if "pib_ano" in bruto:
        for a, v in bruto["pib_ano"].items():
            por(int(a), "pib", round(float(v), 2))
    out = {"anos": anos}

    ipca = bruto["ipca"].dropna()
    ano, mes = ipca.index[-1].year, ipca.index[-1].month
    acum = lambda s: 100 * (float((1 + s / 100).prod()) - 1)
    resto = [acum(s[s.index.month > mes]) for a, s in ipca.groupby(ipca.index.year) if ano - 10 <= a < ano]
    out["ipca_ano"] = {"ano": ano, "acumulado": round(acum(ipca[ipca.index.year == ano]), 2), "ultimo": f"{ano}-{mes:02d}",
                       "faltam": 12 - mes, "media": round(float(np.mean(resto)), 2), "dp": round(float(np.std(resto, ddof=1)), 2)}
    return out


def pib_ibge(bruto, ultimo) -> dict | None:
    """O que a tabela anual precisa para dar o PIB na definição do IBGE (ADR 0081).

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`: ``pib_volume`` (índice trimestral sem ajuste sazonal)
        e ``pib_dessaz``.
    ultimo : pandas.Period
        Último trimestre da base.

    Returns
    -------
    dict or None
        ``nsa``: trimestre (``"2026Q3"``) → índice sem ajuste, até `ultimo`;
        ``bissexto``: efeito do dia a mais no 1º trimestre, em 100·log
        (mínimos quadrados, desde 1999, da diferença entre as variações em 4
        trimestres sem e com ajuste). ``None`` sem a série.
    """
    if "pib_volume" not in bruto:
        return None
    n = bruto["pib_volume"]
    n = n[n.index <= ultimo]
    s = _periodos(bruto["pib_dessaz"])
    d = 100 * (np.log(n).diff(4) - np.log(s).diff(4)).dropna()["1999Q1":]
    b = np.array([(t.quarter == 1) * (float(t.year % 4 == 0) - float(t.year % 4 == 1)) for t in d.index])
    return {"nsa": {str(t): round(float(v), 2) for t, v in n[n.index >= pd.Period(INICIO)].items()},
            "bissexto": round(float((d.to_numpy() * b).sum() / (b ** 2).sum()), 4)}

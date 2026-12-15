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
from fpas.dados import ler_cache as _ler_cache
from fpas.dados import olinda as _olinda
from fpas.dados import salvar_cache as _salvar_cache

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
    capacidade são opcionais: sem elas o modelo continua (estão fora do filtro).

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
    """Base trimestral nas unidades do modelo.

    Agrega as séries mensais por trimestre (só trimestres completos) e converte
    para as unidades do QPM. A amostra começa em `INICIO` (2004T1).

    Parameters
    ----------
    bruto : dict
        Saída de `baixar`.

    Returns
    -------
    pandas.DataFrame
        Índice trimestral (``PeriodIndex``, nome ``trimestre``) e colunas:

        - ``L_GDP``: PIB dessazonalizado, 100·log, base 2004T1 = 0;
        - ``DLA_CPI``, ``DLA_CPIX``: IPCA cheio (IBGE) e núcleo dessazonalizados,
          variação trimestral anualizada contínua (400·Δlog), % a.a.;
        - ``D4L_CPI_TAR``: meta percebida, % a.a. contínua; ``META_CMN`` e
          ``META_PERCEBIDA`` em % a.a. comum, para referência;
        - ``RS``: Selic, média do trimestre, % a.a. contínua; ``RS_RW``: fed
          funds, idem;
        - ``L_Z``: câmbio real bilateral (PTAX × CPI EUA / IPCA), 100·log, base
          2004T1 = 0; ``PTAX``: R$/US$, média do trimestre;
        - ``L_GDP_RW_GAP``: hiato dos EUA (PIB / potencial do CBO), %;
          ``DLA_CPI_RW``: CPI dos EUA, 400·Δlog, % a.a.;
        - ``UNR``: desocupação, %; ``NUCI``: utilização da capacidade, %
          (coletadas, fora do filtro);
        - ``PRIM_T``: resultado primário do setor público consolidado em 12
          meses, % do PIB (+ = superávit), no fim do trimestre; ``DIV``: dívida
          bruta do governo geral, % do PIB, no fim do trimestre;
        - ``E12``: Focus para o IPCA dos próximos 12 meses, média do trimestre,
          % a.a. contínua.
    """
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

    # Núcleo (industriais + serviços), dessazonalizado pelo pipeline
    nuc = dessazonalizar(composto(grupos_ipca(bruto), M.NUCLEO))
    base["DLA_CPIX"] = 400 * np.log(_tri(1 + nuc / 100, lambda x: x.prod()))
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

    tc = trabalho_capacidade(bruto)
    base["UNR"] = tc["UNR"]
    base["NUCI"] = tc["NUCI"]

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
        out["NUCI"] = n.groupby(n.index.to_period("Q")).mean()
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


"""Coleta de séries públicas com novas tentativas e cópia local.

Fontes: BCB (SGS e Olinda), IBGE (SIDRA), FRED e Ipeadata. Toda série baixada vai para
``dados/cache/`` e, se a fonte falhar, a última cópia é usada e a fonte
efetiva fica registrada. Só dados públicos.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

CACHE = Path(__file__).resolve().parent.parent / "dados" / "cache"
"""Pasta das cópias locais das séries (uma CSV por série)."""

NAVEGADOR = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
OLINDA = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
"""Endereço da API de expectativas do BCB (Focus)."""


LIMITE = 3
"""Tempo total de um download, em múltiplos do tempo máximo de espera por dados."""


ESPERA_FORA = 15
"""Espera, em segundos, pela única tentativa num site que não respondeu antes na mesma execução."""

_FORA = set()

RECUSAS = (401, 403, 404, 410)
"""Respostas em que insistir não adianta: o site recusou ou a página não existe."""


_SEGREDO = re.compile(r"((?:api_?key|token|senha|password)=)[^&\s]+", re.I)


def sem_segredo(texto):
    """Texto sem o valor de chaves de API em endereços.

    As mensagens de erro da coleta são gravadas nas vintages e publicadas.

    Parameters
    ----------
    texto : object
        Endereço ou mensagem.

    Returns
    -------
    str
        O texto com ``***`` no lugar da chave.
    """
    return _SEGREDO.sub(r"\1***", str(texto))


class SerieIncompleta(RuntimeError):
    """O download devolveu menos do que a cópia local já tinha."""


FOLGA_FIM = 7
"""Dias que uma série baixada pode terminar antes da cópia local sem ser recusada."""

MINIMO = 0.9
"""Parte mínima das observações da cópia, no período baixado, para aceitar o download."""


INSISTIR = ("apisidra.ibge.gov.br",)
"""Sites que recusam (403) de vez em quando e atendem na tentativa seguinte."""


def _corpo(r, limite):
    # o timeout do urllib vale por leitura: um servidor lento, que manda aos poucos, nunca o atinge
    fim, partes = time.monotonic() + limite, []
    while True:
        b = r.read1(1 << 16)
        if not b:
            break
        partes.append(b)
        if time.monotonic() > fim:
            raise TimeoutError(f"download passou de {limite:.0f} s")
    corpo = b"".join(partes)
    if r.length:        # faltou parte do que o servidor anunciou
        raise OSError(f"download incompleto: faltam {r.length} bytes")
    return corpo


def _get(url, tentativas=4, timeout=60, ua="fpas-qpm/0.1"):
    erro, site = None, urllib.parse.urlsplit(url).netloc
    if site in _FORA:
        tentativas, timeout = 1, min(timeout, ESPERA_FORA)
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                corpo = _corpo(r, LIMITE * timeout)
            _FORA.discard(site)
            return corpo
        except urllib.error.HTTPError as e:
            erro = e
            if e.code in RECUSAS and not (e.code == 403 and site in INSISTIR):
                break
            time.sleep(2 * (i + 1))
        except Exception as e:  # noqa: BLE001
            erro = e
            time.sleep(2 * (i + 1))
    if not isinstance(erro, urllib.error.HTTPError):
        _FORA.add(site)
    raise RuntimeError(sem_segredo(f"falha ao baixar {url}: {erro}")) from erro


def baixar(url, tentativas=4, timeout=60, navegador=False):
    """Conteúdo de uma URL, com novas tentativas.

    Parameters
    ----------
    url : str
        Endereço.
    tentativas : int, default 4
        Número de tentativas, com espera crescente entre elas.
    timeout : int, default 60
        Tempo máximo de cada tentativa, em segundos.
    navegador : bool, default False
        Usar um User-Agent de navegador (alguns sites recusam outros).

    Returns
    -------
    bytes
        Corpo da resposta.

    Raises
    ------
    RuntimeError
        Se todas as tentativas falharem.
    """
    return _get(url, tentativas, timeout, NAVEGADOR if navegador else "fpas-qpm/0.1")


def sgs(codigo, inicio="01/01/2000"):
    """Série do SGS do Banco Central.

    A API às vezes devolve uma página de erro com status 200; a função alterna
    entre a consulta com e sem data inicial e tenta de novo.

    Parameters
    ----------
    codigo : int
        Código da série no SGS.
    inicio : str, default "01/01/2000"
        Data inicial no formato ``dd/mm/aaaa``.

    Returns
    -------
    pandas.Series
        Valores na unidade e frequência da série no SGS, indexados pela data.

    Raises
    ------
    RuntimeError
        Se todas as tentativas falharem.
    """
    base = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json"
    urls = [f"{base}&dataInicial={inicio}", base]
    for i in range(4):
        try:
            d = pd.DataFrame(json.loads(_get(urls[i % 2], tentativas=2)))
            break
        except (json.JSONDecodeError, RuntimeError):
            time.sleep(5 * (i + 1))
    else:
        raise RuntimeError(f"SGS {codigo}: resposta inválida em todas as tentativas")
    d["data"] = pd.to_datetime(d["data"], dayfirst=True)
    return d.set_index("data")["valor"].astype(float)


JANELA_CURTA = 10
"""Dias abaixo dos quais uma janela do SGS pode vir vazia (só fim de semana e feriado)."""


def sgs_janelas(codigo, inicio="2000-01-01", anos=5):
    """Série diária longa do SGS, baixada em janelas.

    O SGS limita as séries diárias a 10 anos por consulta. Uma janela que
    volta com página de erro (status 200) ou vazia é pedida de novo; se não
    vier, a série inteira falha, para não sair com um buraco.

    Parameters
    ----------
    codigo : int
        Código da série.
    inicio : str, default "2000-01-01"
        Data inicial (ISO).
    anos : int, default 5
        Tamanho de cada janela, em anos.

    Returns
    -------
    pandas.Series
        Série diária completa, na unidade do SGS.

    Raises
    ------
    RuntimeError
        Se uma janela não vier em nenhuma das tentativas.
    """
    ini = pd.Timestamp(inicio)
    fim = pd.Timestamp.today().normalize()
    partes = []
    while ini <= fim:
        f = min(ini + pd.DateOffset(years=anos) - pd.Timedelta(days=1), fim)
        url = (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json"
               f"&dataInicial={ini:%d/%m/%Y}&dataFinal={f:%d/%m/%Y}")
        for i in range(4):
            try:
                d = pd.DataFrame(json.loads(_get(url, tentativas=3)))
            except json.JSONDecodeError:
                d = pd.DataFrame()
            if len(d) or (f - ini).days < JANELA_CURTA:
                break
            time.sleep(5 * (i + 1))
        else:
            raise RuntimeError(f"SGS {codigo}: sem resposta válida para {ini:%d/%m/%Y} a {f:%d/%m/%Y}")
        if len(d):
            d["data"] = pd.to_datetime(d["data"], dayfirst=True)
            partes.append(d.set_index("data")["valor"].astype(float))
        ini = f + pd.Timedelta(days=1)
    if not partes:
        raise RuntimeError(f"SGS {codigo}: sem dados")
    s = pd.concat(partes).sort_index()
    return s[~s.index.duplicated(keep="last")]


def fred(serie):
    """Série do FRED (Federal Reserve Bank of St. Louis).

    Usa a API oficial quando há ``FRED_API_KEY`` no ambiente; sem ela, o CSV
    público do site, que às vezes não responde a servidores.

    Parameters
    ----------
    serie : str
        Código da série no FRED, por exemplo ``"GDPC1"``.

    Returns
    -------
    pandas.Series
        Valores na unidade e frequência da série no FRED, sem faltantes.
    """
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


def olinda(recurso, filtro, campos, top=200000):
    """Consulta à API Olinda de expectativas do BCB (Focus).

    Parameters
    ----------
    recurso : str
        Recurso OData, por exemplo ``"ExpectativasMercadoAnuais"``.
    filtro : str
        Filtro OData (``$filter``).
    campos : str
        Campos, separados por vírgula (``$select``).
    top : int, default 200000
        Número máximo de registros.

    Returns
    -------
    pandas.DataFrame
        Registros devolvidos, um por linha.
    """
    q = urllib.parse.urlencode({"$filter": filtro, "$select": campos, "$format": "json",
                                "$top": str(top)}, quote_via=urllib.parse.quote)
    for i in range(3):
        b = _get(OLINDA + recurso + "?" + q, timeout=120)
        try:
            return pd.DataFrame(json.loads(b)["value"])
        except (ValueError, KeyError, TypeError):      # às vezes vem uma página de erro com status 200
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"Focus: resposta inválida em todas as tentativas ({recurso})")


def conferir(nome, datas, antes):
    """Recusa um download vazio ou menor que a cópia local.

    A comparação vale para o período baixado (quem pede um início mais
    recente recebe menos) e até hoje (há séries com datas futuras).

    Parameters
    ----------
    nome : str
        Nome da série, para a mensagem.
    datas : array_like
        Datas do que foi baixado.
    antes : array_like or None
        Datas da cópia local.

    Raises
    ------
    SerieIncompleta
        Se nada veio, se o fim recuou mais que `FOLGA_FIM` dias ou se faltam
        mais de 1 − `MINIMO` das observações.
    """
    d = pd.DatetimeIndex(datas)
    if not len(d):
        raise SerieIncompleta(f"{nome}: download vazio")
    if antes is None or not len(antes):
        return
    a = pd.DatetimeIndex(antes)
    a = a[(a >= d.min()) & (a <= pd.Timestamp.today())]
    if not len(a):
        return
    if d.max() < a.max() - pd.Timedelta(days=FOLGA_FIM):
        raise SerieIncompleta(f"{nome}: download termina em {d.max():%d/%m/%Y}, antes da cópia local")
    if len(d) < MINIMO * len(a):
        raise SerieIncompleta(f"{nome}: download com {len(d)} observações, contra {len(a)} na cópia local")


def salvar_cache(nome, s):
    """Grava a cópia local de uma série, se não for menor que a que já existe.

    Parameters
    ----------
    nome : str
        Nome do arquivo, sem extensão (``dados/cache/<nome>.csv``).
    s : pandas.Series
        Série indexada por data.

    Raises
    ------
    SerieIncompleta
        Se a série perde dados da cópia (`conferir`); a cópia fica como estava.
    """
    antes = ler_cache(nome)
    conferir(nome, s.index, None if antes is None else antes.index)
    CACHE.mkdir(parents=True, exist_ok=True)
    s.rename("valor").to_csv(CACHE / f"{nome}.csv", index_label="data")


def ler_cache(nome):
    """Lê a cópia local de uma série.

    Parameters
    ----------
    nome : str
        Nome do arquivo, sem extensão.

    Returns
    -------
    pandas.Series or None
        Série indexada por data, ou ``None`` se não houver cópia.
    """
    f = CACHE / f"{nome}.csv"
    if not f.exists():
        return None
    return pd.read_csv(f, parse_dates=["data"]).set_index("data")["valor"]


def com_copia(nome, baixar_fn, descricao):
    """Baixa uma série e guarda cópia; se falhar, usa a última cópia.

    Um download vazio ou menor que a cópia (`conferir`) conta como falha.

    Parameters
    ----------
    nome : str
        Nome da cópia local (``dados/cache/<nome>.csv``).
    baixar_fn : callable
        Função sem argumentos que devolve a série (``pandas.Series``).
    descricao : str
        Descrição da fonte, por exemplo ``"BCB SGS 433"``.

    Returns
    -------
    serie : pandas.Series
        Série baixada ou a cópia local.
    fonte : str
        Fonte efetiva: a descrição, ou a descrição com a data da cópia e o erro.

    Raises
    ------
    Exception
        Se o download falhar e não houver cópia local.
    """
    try:
        s = baixar_fn()
        salvar_cache(nome, s)
        return s, descricao
    except Exception as e:  # noqa: BLE001
        c = ler_cache(nome)
        if c is None:
            raise
        return c, f"{descricao}, cópia local até {c.index.max():%d/%m/%Y} (download falhou: {e})"


def serie_sgs(codigo, inicio="01/01/2000"):
    """Série do SGS com cópia local em ``dados/cache/sgs_<código>.csv``.

    A cópia é comum a todos os que usam a série: quem pede um início mais
    recente não apaga o começo, e a cópia volta cortada em `inicio`.

    Parameters
    ----------
    codigo : int
        Código da série.
    inicio : str, default "01/01/2000"
        Data inicial (``dd/mm/aaaa``).

    Returns
    -------
    serie : pandas.Series
        Série na unidade e frequência do SGS.
    fonte : str
        Fonte efetiva (ver `com_copia`).
    """
    nome, desc = f"sgs_{codigo}", f"BCB SGS {codigo}"
    c = ler_cache(nome)
    try:
        s = sgs(codigo, inicio)
        antes = None if c is None else c.loc[pd.to_datetime(inicio, dayfirst=True):].index
        conferir(desc, s.index, antes)
        if antes is not None and len(antes) and s.index.min() > antes.min() + pd.Timedelta(days=FOLGA_FIM):
            raise SerieIncompleta(f"{desc}: download começa em {s.index.min():%d/%m/%Y}, depois da cópia local")
    except Exception as e:  # noqa: BLE001
        if c is None:
            raise
        c = c.loc[pd.to_datetime(inicio, dayfirst=True):]
        return c, f"{desc}, cópia local até {c.index.max():%d/%m/%Y} (download falhou: {e})"
    salvar_cache(nome, s if c is None else pd.concat([c[c.index < s.index[0]], s]))
    return s, desc


IPEADATA = "https://www.ipeadata.gov.br/api/odata4/"
"""Endereço da API OData do Ipeadata."""


SIDRA = "https://apisidra.ibge.gov.br/values/"
"""Endereço da API de valores do SIDRA (IBGE)."""


def sidra(tabela, variavel, classificacao=None, categorias=None, periodos="all", nivel="n1/all"):
    """Valores de uma tabela do SIDRA, em formato longo.

    Parameters
    ----------
    tabela : int
        Número da tabela (por exemplo, 6588 para o LSPA).
    variavel : int
        Código da variável.
    classificacao : int, optional
        Código da classificação (por exemplo, 48 para os produtos do LSPA).
    categorias : list of int, optional
        Categorias da classificação; com `classificacao` e sem categorias,
        todas.
    periodos : str, default "all"
        Períodos (``"all"``, ``"last 12"`` ou códigos separados por vírgula).
    nivel : str, default "n1/all"
        Nível territorial (Brasil).

    Returns
    -------
    pandas.DataFrame
        Colunas ``periodo`` (código do SIDRA: ``AAAA``, ``AAAAMM`` ou
        ``AAAATT``), ``categoria`` (código, ou ``None``) e ``valor`` (na
        unidade da tabela; sem dado vira ``NaN``).
    """
    url = f"{SIDRA}t/{tabela}/{nivel}/v/{variavel}/p/{periodos.replace(' ', '%20')}"
    if classificacao is not None:
        url += f"/c{classificacao}/" + (",".join(str(c) for c in categorias) if categorias else "all")
    linhas = json.loads(_get(url, timeout=180))
    cab, linhas = linhas[0], linhas[1:]
    kp = next(k for k, v in cab.items() if k.endswith("C") and k.startswith("D") and any(
        x in v for x in ("Mês", "Trimestre", "Ano")))
    kc = None
    if classificacao is not None:
        kc = [k for k, v in cab.items() if k.startswith("D") and k.endswith("C")][-1]
    return pd.DataFrame({"periodo": [l[kp] for l in linhas],
                         "categoria": [int(l[kc]) if kc else None for l in linhas],
                         "valor": pd.to_numeric([l["V"] for l in linhas], errors="coerce")})


ENCERRADAS = (2938, 1419)
"""Tabelas do SIDRA que não mudam mais (estruturas antigas do IPCA): baixadas uma vez só."""


def tabela_sidra(nome, tabela, variavel, classificacao=None, categorias=None, periodos="all"):
    """Tabela do SIDRA com cópia local em ``dados/cache/sidra_<nome>.csv``.

    As tabelas de `ENCERRADAS` só são baixadas se não houver cópia: se os
    itens pedidos mudarem, use outro `nome`.

    Parameters
    ----------
    nome : str
        Nome da cópia local.
    tabela, variavel, classificacao, categorias, periodos
        Ver `sidra`.

    Returns
    -------
    tabela : pandas.DataFrame
        Saída de `sidra` (``periodo`` como texto).
    fonte : str
        Fonte efetiva.
    """
    arq = CACHE / f"sidra_{nome}.csv"
    desc = f"IBGE SIDRA {tabela}"
    if tabela in ENCERRADAS and arq.exists():
        return pd.read_csv(arq, dtype={"periodo": str}), f"{desc} (tabela encerrada)"
    try:
        t = sidra(tabela, variavel, classificacao, categorias, periodos)
        if t.empty:
            raise RuntimeError("tabela vazia")
        CACHE.mkdir(parents=True, exist_ok=True)
        t.to_csv(arq, index=False)
        return t, desc
    except Exception as e:  # noqa: BLE001
        if not arq.exists():
            raise
        t = pd.read_csv(arq, dtype={"periodo": str})
        return t, f"{desc}, cópia local até {t['periodo'].max()} (download falhou: {e})"


def ipeadata(codigo):
    """Série do Ipeadata pela API OData.

    Parameters
    ----------
    codigo : str
        Código da série (``SERCODIGO``), por exemplo ``"FUNCEX12_TTR12"``.

    Returns
    -------
    pandas.Series
        Valores na unidade e frequência da série, índice na data de
        referência, sem faltantes.
    """
    url = IPEADATA + f"ValoresSerie(SERCODIGO='{codigo}')"
    v = pd.DataFrame(json.loads(_get(url, timeout=90))["value"])
    d = pd.to_datetime(v["VALDATA"].str.slice(0, 10))
    return pd.Series(pd.to_numeric(v["VALVALOR"], errors="coerce").values, index=d, name=codigo).dropna().sort_index()


def serie_ipeadata(codigo):
    """Série do Ipeadata com cópia local em ``dados/cache/ipea_<código>.csv``.

    Parameters
    ----------
    codigo : str
        Código da série no Ipeadata.

    Returns
    -------
    serie : pandas.Series
        Série na unidade e frequência do Ipeadata.
    fonte : str
        Fonte efetiva (ver `com_copia`).
    """
    return com_copia(f"ipea_{codigo}", lambda: ipeadata(codigo), f"Ipeadata {codigo}")


def yahoo(ticker, inicio="2007-01-01", ate=None):
    """Fechamento diário de um ativo no Yahoo Finance.

    Usa o pacote ``yfinance`` (que obtém os cookies exigidos pelo Yahoo) e,
    se ele falhar, a API de gráficos diretamente.

    Só dias fechados: a barra do dia corrente é parcial e o Yahoo a revisa
    depois, então o último dia aceito é `ate` (padrão: ontem).

    Parameters
    ----------
    ticker : str
        Código no Yahoo (``"^GSPC"``, ``"BZ=F"``).
    inicio : str, default "2007-01-01"
        Data inicial (ISO).
    ate : str, optional
        Último dia aceito (ISO). Padrão: ontem.

    Returns
    -------
    pandas.Series
        Fechamento diário, na moeda e unidade do ativo, indexado por data.
    """
    s = None
    try:  # o pacote yfinance cuida dos cookies que o Yahoo exige de servidores (sem eles, HTTP 429)
        import yfinance as yf
        h = yf.Ticker(ticker).history(start=inicio, interval="1d", auto_adjust=False, timeout=60)
        if len(h):
            s = pd.Series(h["Close"].to_numpy(float), index=pd.DatetimeIndex(h.index.tz_localize(None)).normalize(), name="valor")
    except Exception:  # noqa: BLE001 - tenta a API direta
        s = None
    if s is None:
        p1 = int(pd.Timestamp(inicio).timestamp())
        p2 = int(pd.Timestamp.today().normalize().timestamp()) + 86400
        url = (f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}"
               f"?period1={p1}&period2={p2}&interval=1d&events=history")
        r = json.loads(_get(url, ua=NAVEGADOR))["chart"]["result"][0]
        off = r["meta"].get("gmtoffset", 0)
        datas = pd.to_datetime(np.asarray(r["timestamp"]) + off, unit="s").normalize()
        s = pd.Series(r["indicators"]["quote"][0]["close"], index=datas, dtype=float, name="valor")
    s = s[~s.index.duplicated(keep="last")]
    fim = pd.Timestamp(ate) if ate else pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    s = s[(s > 0) & (s.index <= fim)].dropna()
    s.index.name = "data"
    return s


def serie_yahoo(ticker, inicio="2007-01-01"):
    """Série do Yahoo Finance com cópia local em ``dados/cache/yh_<ticker>.csv``.

    Parameters
    ----------
    ticker : str
        Código no Yahoo.
    inicio : str, default "2007-01-01"
        Data inicial (ISO).

    Returns
    -------
    serie : pandas.Series
        Fechamento diário.
    fonte : str
        Fonte efetiva (ver `com_copia`).
    """
    nome = "yh_" + "".join(c if c.isalnum() else "_" for c in ticker)
    return com_copia(nome, lambda: yahoo(ticker, inicio), f"Yahoo Finance {ticker}")


def serie_fred(codigo):
    """Série do FRED com cópia local em ``dados/cache/fred_<código>.csv``.

    Parameters
    ----------
    codigo : str
        Código no FRED.

    Returns
    -------
    serie : pandas.Series
        Série na unidade e frequência do FRED.
    fonte : str
        Fonte efetiva (ver `com_copia`).
    """
    sufixo = " (API)" if os.environ.get("FRED_API_KEY") else ""
    return com_copia(f"fred_{codigo}", lambda: fred(codigo), f"FRED {codigo}{sufixo}")


def preencher_cpi_eua(s):
    """CPI dos EUA com o mês sem divulgação preenchido (ADR 0082).

    Um mês que falta no meio da série recebe a média dos dois meses anteriores.
    Só vale para falha isolada, com os dois meses anteriores divulgados: dois
    meses seguidos sem dado, ou o fim da série, ficam em branco.

    Parameters
    ----------
    s : pandas.Series
        CPI mensal em nível (índice), datado no primeiro dia do mês. Não é
        alterado.

    Returns
    -------
    pandas.Series
        A mesma série com os meses preenchidos.
    """
    s = s.dropna().sort_index()
    if s.empty:
        return s
    c = s.asfreq("MS")
    falta = c.isna() & c.shift(1).notna() & c.shift(2).notna() & c.shift(-1).notna()
    return c.where(~falta, (c.shift(1) + c.shift(2)) / 2).dropna()


URL_TESOURO_DIRETO = ("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/"
                      "resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/precotaxatesourodireto.csv")
"""Preços e taxas diários dos títulos do Tesouro Direto (Tesouro Transparente, dados abertos)."""

TIPOS_TESOURO = {
    "Tesouro Prefixado": "LTN",
    "Tesouro Prefixado com Juros Semestrais": "NTN-F",
    "Tesouro IPCA+": "NTN-B Principal",
    "Tesouro IPCA+ com Juros Semestrais": "NTN-B",
}
"""Títulos usados na curva (nome no Tesouro Direto → sigla)."""


def _tesouro_fim_de_mes(conteudo):
    import io
    t = pd.read_csv(io.BytesIO(conteudo), sep=";", decimal=",", encoding="latin-1")
    t.columns = [c.strip() for c in t.columns]
    t = t[t["Tipo Titulo"].isin(TIPOS_TESOURO)].copy()
    t["data"] = pd.to_datetime(t["Data Base"], dayfirst=True)
    t["vencimento"] = pd.to_datetime(t["Data Vencimento"], dayfirst=True)
    t["taxa"] = pd.to_numeric(t["Taxa Compra Manha"], errors="coerce")
    t = t[t["taxa"] > 0]
    fim = t.groupby(t["data"].dt.to_period("M"))["data"].transform("max")
    t = t[t["data"] == fim]
    t["tipo"] = t["Tipo Titulo"].map(TIPOS_TESOURO)
    return t[["data", "tipo", "vencimento", "taxa"]].sort_values(["data", "tipo", "vencimento"]).reset_index(drop=True)


def tesouro_direto():
    """Taxas dos títulos prefixados e indexados ao IPCA no último dia útil de cada mês.

    Baixa o arquivo diário do Tesouro Direto (`URL_TESOURO_DIRETO`), fica com
    os títulos de `TIPOS_TESOURO` e o último dia de cada mês, e guarda a cópia
    em ``dados/cache/tesouro_direto.csv``. Se o download falhar, usa a cópia.

    Returns
    -------
    tabela : pandas.DataFrame
        Colunas ``data`` (último dia útil do mês), ``tipo`` (sigla),
        ``vencimento`` e ``taxa`` (taxa de compra da manhã, % a.a., base 252;
        real para os títulos IPCA+).
    fonte : str
        Fonte efetiva.
    """
    arq = CACHE / "tesouro_direto.csv"
    desc = "Tesouro Direto (Tesouro Transparente), taxas de compra"
    try:
        t = _tesouro_fim_de_mes(baixar(URL_TESOURO_DIRETO, timeout=180, navegador=True))
        conferir("Tesouro Direto", t["data"].unique(), pd.read_csv(arq, parse_dates=["data"])["data"].unique() if arq.exists() else None)
        CACHE.mkdir(parents=True, exist_ok=True)
        t.to_csv(arq, index=False)
        return t, desc
    except Exception as e:  # noqa: BLE001
        if not arq.exists():
            raise
        t = pd.read_csv(arq, parse_dates=["data", "vencimento"])
        return t, f"{desc}, cópia local até {t['data'].max():%d/%m/%Y} (download falhou: {e})"


def informacao(series):
    """Conjunto de informação de uma edição: último dado e assinatura de cada série.

    Registra, para cada série usada, a última data disponível, o número de
    observações e um hash curto dos valores. Permite saber, depois, com que
    dados cada edição foi feita.

    Parameters
    ----------
    series : dict of pandas.Series
        Séries usadas, por nome.

    Returns
    -------
    dict
        ``{nome: {"ultimo": "AAAA-MM-DD", "n": int, "hash": str}}``.
    """
    out = {}
    for nome, s in series.items():
        s = s.dropna()
        h = hashlib.sha256(pd.util.hash_pandas_object(s.round(8), index=True).values.tobytes()).hexdigest()[:12]
        out[nome] = {"ultimo": f"{s.index.max():%Y-%m-%d}" if len(s) else None, "n": int(len(s)), "hash": h}
    return out

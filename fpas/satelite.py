"""Contrato dos satélites do FPAS ([ADR 0021](../../adr/0021-satelites-como-produtos-independentes.md)).

Cada satélite (``satelites/<chave>/``) tem:

- ``ficha.toml``: pergunta, tema, variáveis, unidades, frequência, horizonte,
  fontes, agenda, critério de avaliação, skill espelhada, modos e mapeamento
  para o QPM (lida por `ler_ficha`);
- ``modelo.py`` (ou equivalente): as contas;
- ``rodar.py``: linha de comando padrão (`argumentos`), que monta uma edição
  (`edicao`) e grava (`gravar`);
- ``ponte.py`` (opcional): traduz a edição em sugestões de tune do QPM.

Modos de uso: **independente** (só dados públicos, relatório próprio) e
**condicionado** (refeito com as premissas da projeção da casa vigente). A
ponte para o QPM vale nos dois: a edição traz as sugestões de tune.

Uma edição tem sempre os mesmos campos, para que o painel e o relatório sejam
gerados sem código específico de cada satélite: ``resumo``, ``tabelas``,
``graficos``, ``avaliacao``, ``sugestoes``, ``informacao``, ``fontes`` e
``avisos``, mais ``dados`` (conteúdo próprio do satélite).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODOS = ("independente", "condicionado")
TEMAS = ("Preços e salários", "Atividade e trabalho", "Juros, crédito e Copom", "Câmbio e externo", "Fiscal", "Energia", "Hiato e riscos")
"""Temas das fichas, na ordem das sub-abas do painel; todo satélite tem um deles."""
CAMPOS_FICHA = ("chave", "nome", "pergunta", "tema", "frequencia", "horizonte", "modos", "criterio", "metodo")


def ler_ficha(pasta):
    """Lê e confere a ficha de um satélite.

    Parameters
    ----------
    pasta : str or pathlib.Path
        Pasta do satélite (``satelites/<chave>``).

    Returns
    -------
    dict
        Conteúdo de ``ficha.toml``.

    Raises
    ------
    ValueError
        Se faltar um campo obrigatório (`CAMPOS_FICHA`) ou um modo for
        desconhecido.
    """
    pasta = Path(pasta)
    f = tomllib.loads((pasta / "ficha.toml").read_text())
    falta = [c for c in CAMPOS_FICHA if c not in f]
    if falta:
        raise ValueError(f"{pasta.name}/ficha.toml: faltam {falta}")
    ruins = [m for m in f["modos"] if m not in MODOS]
    if ruins:
        raise ValueError(f"{pasta.name}/ficha.toml: modos desconhecidos {ruins}")
    return f


def argumentos(descricao, ficha):
    """Parser de linha de comando padrão dos satélites.

    Opções: ``--modo`` (independente ou condicionado, conforme a ficha),
    ``--casa`` (resultado congelado a usar no modo condicionado; padrão: a
    rodada vigente), ``--saida`` (pasta para uma edição avulsa, com relatório,
    sem tocar em ``saida/``) e ``--forcar`` (compara o resultado, e não só a informação: grava se ele mudou).

    Parameters
    ----------
    descricao : str
        Descrição do satélite, para a ajuda.
    ficha : dict
        Ficha do satélite.

    Returns
    -------
    argparse.ArgumentParser
        Parser, ao qual o satélite pode acrescentar opções próprias.
    """
    ap = argparse.ArgumentParser(description=descricao)
    ap.add_argument("--modo", choices=list(ficha["modos"]), default="independente")
    ap.add_argument("--casa", default="", help="resultado congelado (padrão: a rodada vigente)")
    ap.add_argument("--saida", default="", help="pasta de uma edição avulsa, com relatório")
    ap.add_argument("--forcar", action="store_true", help="compara o resultado, e não só a informação: grava se ele mudou")
    return ap


def casa_vigente(caminho="", raiz=RAIZ):
    """Projeção da casa usada no modo condicionado.

    Parameters
    ----------
    caminho : str, optional
        Caminho de um ``.resultado.json``. Vazio: a rodada vigente (a última
        congelada).
    raiz : pathlib.Path, optional
        Raiz do repositório.

    Returns
    -------
    resultado : dict
        Resultado congelado, com ``projecao`` (séries trimestrais na unidade
        exibida) e ``trimestres_proj``.
    nome : str
        Nome do arquivo.

    Raises
    ------
    FileNotFoundError
        Se não houver rodada congelada.
    """
    if caminho:
        p = Path(caminho)
    else:
        rods = sorted((raiz / "rodadas").glob("*.resultado.json"),
                      key=lambda f: json.loads(f.read_text()).get("congelado_em") or "")
        if not rods:
            raise FileNotFoundError("nenhuma rodada congelada para o modo condicionado")
        p = rods[-1]
    return json.loads(p.read_text()), p.name


def tabela(titulo, colunas, linhas, nota="", decimais=None, chave=""):
    """Tabela de uma edição.

    Parameters
    ----------
    titulo : str
        Título.
    colunas : list of str
        Cabeçalhos, com a unidade quando couber.
    linhas : list of list
        Valores; números são formatados pelo painel e pelo relatório.
    nota : str, optional
        Nota de rodapé (definições, fontes, amostra).
    decimais : int or list of int, optional
        Casas decimais (uma para todas as colunas numéricas ou uma por coluna).
    chave : str, optional
        Identificador estável (para CSV e links).

    Returns
    -------
    dict
        Tabela no formato da edição.
    """
    return {"chave": chave or titulo.lower()[:40], "titulo": titulo, "colunas": list(colunas),
            "linhas": [list(l) for l in linhas], "nota": nota, "decimais": decimais}


def grafico(titulo, x, series, unidade="", nota="", chave=""):
    """Gráfico de linhas de uma edição.

    Parameters
    ----------
    titulo : str
        Título.
    x : list of str
        Rótulos do eixo horizontal (datas, trimestres, meses).
    series : list of dict
        Cada série tem ``nome``, ``valores`` (alinhados a `x`, ``None`` onde
        não há) e, opcionalmente, ``estilo`` (``"linha"``, ``"tracejado"``,
        ``"pontos"`` ou ``"barras"``) e ``inferior``/``superior`` para uma
        banda sombreada.
    unidade : str, optional
        Unidade do eixo vertical.
    nota : str, optional
        Nota de rodapé.
    chave : str, optional
        Identificador estável.

    Returns
    -------
    dict
        Gráfico no formato da edição.
    """
    return {"chave": chave or titulo.lower()[:40], "titulo": titulo, "x": list(x), "series": series,
            "unidade": unidade, "nota": nota}


def sugestao(var, trimestre, valor, fonte, detalhe="", banda=None, opcao=None):
    """Sugestão de tune para o QPM.

    Parameters
    ----------
    var : str
        Variável tunável do QPM (`qpm.modelo.TUNAVEIS`).
    trimestre : str
        Trimestre (``"2026Q4"``).
    valor : float
        Valor na unidade exibida do QPM (% a.a. comum, %, R$/US$).
    fonte : str
        Origem, gravada no motivo do tune.
    detalhe : str, optional
        Detalhe curto (meses usados, modelo, premissa).
    banda : tuple of float, optional
        Intervalo de 90% do satélite para o valor, na mesma unidade.
    opcao : str, optional
        Opção de projeção do satélite (``"BEER"``, ``"a termo"``...), quando
        ele oferece mais de uma trajetória; o painel agrupa as sugestões por
        satélite e opção.

    Returns
    -------
    dict
        Sugestão no formato da edição.
    """
    s = {"var": var, "trimestre": trimestre, "valor": round(float(valor), 4), "fonte": fonte,
         "meses": detalhe, "detalhe": detalhe,
         "banda": None if banda is None else [round(float(banda[0]), 4), round(float(banda[1]), 4)]}
    if opcao:
        s["opcao"] = opcao
    return s


def edicao(ficha, identificador, modo, chave, resumo=(), tabelas=(), graficos=(), avaliacao=None,
           sugestoes=(), informacao=None, fontes=None, avisos=(), dados=None, casa=None, origem=""):
    """Monta uma edição no formato comum.

    Parameters
    ----------
    ficha : dict
        Ficha do satélite.
    identificador : str
        Identificador da edição (por exemplo, o último mês de dado, ``"2026-11"``).
    modo : {"independente", "condicionado"}
        Modo em que a edição foi feita.
    chave : object
        O que define "informação nova": se igual à da última edição, nada é
        gravado (salvo ``--forcar``).
    resumo : sequence of str, optional
        Destaques, em frases curtas.
    tabelas, graficos : sequence of dict, optional
        Saídas de `tabela` e `grafico`.
    avaliacao : dict, optional
        Saída de `fpas.avaliacao.resumo`.
    sugestoes : sequence of dict, optional
        Saídas de `sugestao` (a ponte para o QPM).
    informacao : dict, optional
        Conjunto de informação (`fpas.dados.informacao`).
    fontes : dict, optional
        Fonte efetiva de cada série.
    avisos : sequence of str, optional
        Avisos de dados ou de modelo.
    dados : dict, optional
        Conteúdo próprio do satélite (para quem usa a edição diretamente).
    casa : str, optional
        Resultado congelado usado (modo condicionado).
    origem : str, optional
        Descrição curta do conjunto de informação ("IPCA até nov/26").

    Returns
    -------
    dict
        Edição pronta para `gravar`.
    """
    if modo not in ficha["modos"]:
        raise ValueError(f"{ficha['chave']}: modo {modo} não previsto na ficha")
    return {
        "satelite": ficha["chave"], "nome": ficha["nome"], "edicao": identificador, "modo": modo,
        "casa": casa, "origem": origem, "chave": chave,
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "resumo": list(resumo), "tabelas": list(tabelas), "graficos": list(graficos),
        "avaliacao": avaliacao or {"status": "premissa", "aprovado": None, "criterio": "sem avaliação", "tabela": None},
        "sugestoes": list(sugestoes), "informacao": informacao or {}, "fontes": fontes or {},
        "avisos": list(avisos), "dados": dados or {},
    }


def pasta_saida(pasta, modo):
    """Pasta das edições de um satélite num modo.

    Parameters
    ----------
    pasta : pathlib.Path
        Pasta do satélite.
    modo : str
        Modo da edição.

    Returns
    -------
    pathlib.Path
        ``saida/`` no modo independente; ``saida/condicionado/`` no condicionado.
    """
    return Path(pasta) / "saida" / ("condicionado" if modo == "condicionado" else "")


TOLERANCIA = 1e-8
"""Diferença numérica, relativa ou absoluta, que conta como a mesma projeção (ruído de máquina)."""

CONTEUDO = ("chave", "modo", "casa", "relatorio", "resumo", "tabelas", "graficos", "avaliacao", "avisos", "sugestoes", "dados")
"""Campos que fazem o resultado de uma edição; hora, nome, origem e informação só o descrevem."""


def _iguais(a, b):
    num = (int, float)
    if isinstance(a, num) and isinstance(b, num) and not isinstance(a, bool) and not isinstance(b, bool):
        return a == b or math.isclose(a, b, rel_tol=TOLERANCIA, abs_tol=TOLERANCIA) or (math.isnan(a) and math.isnan(b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_iguais(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(_iguais, a, b))
    return a == b


def mesmo_resultado(antes, ed):
    """Se duas edições têm o mesmo resultado.

    Compara `CONTEUDO`, com `TOLERANCIA` nos números, e as fontes sem a
    mensagem de erro do download, que muda a cada tentativa. A vintage citada
    em ``dados`` não conta: a base que importa está na ``chave``.

    Parameters
    ----------
    antes, ed : dict
        Edições (`edicao`).

    Returns
    -------
    bool
    """
    def conteudo(e):
        e = json.loads(json.dumps(e, ensure_ascii=False, default=str))
        c = {k: e.get(k) for k in CONTEUDO}
        if isinstance(c["dados"], dict):
            c["dados"].pop("vintage", None)
        c["fontes"] = {k: re.sub(r" \(download falhou.*", " (cópia)", str(v), flags=re.S) for k, v in (e.get("fontes") or {}).items()}
        return c
    return _iguais(conteudo(antes), conteudo(ed))


def _versao_relatorio(pasta):
    # mudança no gerador do relatório ou na ficha muda os arquivos, mesmo com os mesmos números
    h = hashlib.sha1()
    for p in (Path(__file__).with_name("relatorio.py"), Path(pasta) / "ficha.toml"):
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def gravar(pasta, ed, forcar=False, saida=""):
    """Grava uma edição, o histórico de edições e o relatório.

    No uso normal, grava em ``saida/`` (ou ``saida/condicionado/``):
    ``ultima.json``, ``<edição>.json``, ``edicoes.json`` (histórico, a mais
    recente primeiro) e o relatório da última edição (``relatorio.md``,
    ``relatorio.html`` e um CSV por tabela). Só grava se a ``chave`` mudou
    desde a última edição ou, com `forcar`, se o resultado mudou
    (`mesmo_resultado`): código novo com os mesmos números não regrava nada
    (ADR 0075). Com `saida`, grava tudo numa pasta avulsa, sem tocar no
    histórico.

    Parameters
    ----------
    pasta : pathlib.Path
        Pasta do satélite.
    ed : dict
        Edição (`edicao`).
    forcar : bool, default False
        Comparar o resultado, e não só a chave (o código pode ter mudado).
    saida : str, optional
        Pasta avulsa.

    Returns
    -------
    bool
        ``True`` se gravou.
    """
    from . import relatorio

    pasta = Path(pasta)
    ficha = ler_ficha(pasta)
    destino = Path(saida) if saida else pasta_saida(pasta, ed["modo"])
    destino.mkdir(parents=True, exist_ok=True)
    ultima = destino / "ultima.json"
    ed = {**ed, "relatorio": _versao_relatorio(pasta)}
    if not saida and ultima.exists():
        antes = json.loads(ultima.read_text())
        if not forcar and antes.get("chave") == ed["chave"]:
            print(f"{ed['satelite']}: sem informação nova ({ed['edicao']}); nada a gravar")
            return False
        if forcar and mesmo_resultado(antes, ed):
            print(f"{ed['satelite']}: mesmo resultado da edição {antes['edicao']}; nada a gravar")
            return False
    texto = json.dumps(ed, ensure_ascii=False, indent=1, default=str)
    ultima.write_text(texto)
    if not saida:
        nome = str(ed["edicao"]).replace("/", "-")
        (destino / f"{nome}.json").write_text(texto)
        hist_f = destino / "edicoes.json"
        hist = json.loads(hist_f.read_text()) if hist_f.exists() else []
        hist = [h for h in hist if h.get("edicao") != ed["edicao"]]
        hist.insert(0, {"edicao": ed["edicao"], "arquivo": f"{nome}.json", "gerado_em": ed["gerado_em"],
                        "modo": ed["modo"], "status": (ed.get("avaliacao") or {}).get("status"),
                        "resumo": ed["resumo"][0] if ed["resumo"] else ""})
        hist_f.write_text(json.dumps(hist, ensure_ascii=False, indent=1))
    relatorio.gerar(ficha, ed, destino)
    print(f"{ed['satelite']}: edição {ed['edicao']} ({ed['modo']}) gravada em {destino}")
    return True

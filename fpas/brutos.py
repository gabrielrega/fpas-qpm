"""Vintages dos dados brutos: recupera as séries como eram numa vintage ou edição.

Cada execução no Actions grava a vintage ou a edição e as cópias locais dos
dados (`dados/cache`) no mesmo commit, e o git guarda todas as versões. Este
módulo dá nome a isso (ADR 0072): a vintage registra em ``brutos.json`` o
identificador git de cada arquivo usado, e `restaurar` devolve os arquivos.
Nada é copiado de novo no repositório.

Uso: ``python -m fpas.brutos <vintage ou arquivo de edição> --saida DIR``

Precisa do histórico completo do git (num clone raso, ``git fetch --unshallow``).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path

import pandas as pd

from .dados import CACHE

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = "brutos.json"
"""Nome do manifesto na pasta da vintage."""


def identificador(conteudo):
    """Identificador git (SHA-1 do blob) de um conteúdo.

    Parameters
    ----------
    conteudo : bytes
        Conteúdo do arquivo.

    Returns
    -------
    str
    """
    return hashlib.sha1(b"blob %d\0" % len(conteudo) + conteudo).hexdigest()


def manifesto(pasta=CACHE):
    """Identificador de cada arquivo de dados brutos.

    Parameters
    ----------
    pasta : pathlib.Path
        Pasta das cópias locais.

    Returns
    -------
    dict
        Caminho relativo → identificador git.
    """
    pasta = Path(pasta)
    return {p.relative_to(pasta).as_posix(): identificador(p.read_bytes()) for p in sorted(pasta.rglob("*")) if p.is_file()}


def _git(*args, raiz=RAIZ):
    r = subprocess.run(["git", *args], cwd=raiz, capture_output=True)
    if r.returncode:
        raise LookupError(r.stderr.decode(errors="ignore").strip() or f"git {args[0]} falhou")
    return r.stdout


def arquivos(alvo, raiz=RAIZ):
    """Dados brutos de uma vintage ou edição.

    Com ``brutos.json``, vale o manifesto; sem ele (vintages anteriores à
    1.30.0 e edições dos satélites), vale o commit que gravou o alvo pela
    última vez.

    Parameters
    ----------
    alvo : str
        Nome da vintage (``"2026-12-23-5"``) ou caminho de uma edição
        (``"satelites/pib/saida/2026T4-m1.json"``).
    raiz : pathlib.Path
        Raiz do repositório.

    Returns
    -------
    dict
        Caminho relativo a ``dados/cache`` → identificador git.

    Raises
    ------
    LookupError
        Se o alvo não existe ou não está no git, ou se o clone é raso e o alvo
        não tem manifesto.
    """
    raiz = Path(raiz)
    p = raiz / "vintages" / alvo
    if not p.is_dir():
        p = raiz / alvo
    if not p.exists():
        raise LookupError(f"não achei a vintage nem a edição {alvo}")
    if (p / ARQUIVO).exists():
        return json.loads((p / ARQUIVO).read_text(encoding="utf-8"))
    if _git("rev-parse", "--is-shallow-repository", raiz=raiz).strip() == b"true":
        # num clone raso, o git atribuiria o alvo ao commit mais antigo do clone, com os dados errados
        raise LookupError("clone raso: rode git fetch --unshallow antes de recuperar um alvo sem manifesto")
    commit = _git("log", "-1", "--format=%H", "--", str(p.relative_to(raiz)), raiz=raiz).decode().strip()
    if not commit:
        raise LookupError(f"{alvo} não está no histórico do git")
    out = {}
    for linha in _git("ls-tree", "-r", "-z", commit, "dados/cache", raiz=raiz).decode().split("\0"):
        if linha:
            info, nome = linha.split("\t", 1)
            out[nome[len("dados/cache/"):]] = info.split()[2]
    return out


def ler(alvo, serie, raiz=RAIZ):
    """Uma série como era numa vintage ou edição.

    Parameters
    ----------
    alvo : str
        Como em `arquivos`.
    serie : str
        Nome da cópia local, sem extensão (``"sgs_433"``).
    raiz : pathlib.Path
        Raiz do repositório.

    Returns
    -------
    pandas.Series or pandas.DataFrame
        Série indexada por data; as tabelas do SIDRA e do Focus voltam como
        gravadas.
    """
    b = _git("cat-file", "blob", arquivos(alvo, raiz)[f"{serie}.csv"], raiz=raiz)
    d = pd.read_csv(io.BytesIO(b))
    if list(d.columns) == ["data", "valor"]:
        return d.assign(data=pd.to_datetime(d["data"])).set_index("data")["valor"]
    return d


def restaurar(alvo, destino, raiz=RAIZ):
    """Grava numa pasta os dados brutos de uma vintage ou edição.

    Parameters
    ----------
    alvo : str
        Como em `arquivos`.
    destino : pathlib.Path
        Pasta de saída.
    raiz : pathlib.Path
        Raiz do repositório.

    Returns
    -------
    gravados : int
        Arquivos gravados.
    faltam : list of str
        Arquivos do manifesto que não estão no histórico do git.
    """
    destino, n, faltam = Path(destino), 0, []
    for nome, sha in arquivos(alvo, raiz).items():
        try:
            b = _git("cat-file", "blob", sha, raiz=raiz)
        except LookupError:
            faltam.append(nome)
            continue
        f = destino / nome
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b)
        n += 1
    return n, faltam


def main(argv=None):
    """Restaura os dados brutos numa pasta.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando.

    Returns
    -------
    int
        0, ou 1 se faltou algum arquivo.
    """
    ap = argparse.ArgumentParser(description="Dados brutos de uma vintage ou edição")
    ap.add_argument("alvo", help="vintage (2026-12-23-5) ou arquivo de edição")
    ap.add_argument("--saida", required=True, help="pasta de saída")
    a = ap.parse_args(argv)
    n, faltam = restaurar(a.alvo, a.saida)
    print(f"{n} arquivos de {a.alvo} em {a.saida}" + (f"; fora do histórico do git: {', '.join(faltam)}" if faltam else ""))
    return 1 if faltam else 0


if __name__ == "__main__":
    raise SystemExit(main())

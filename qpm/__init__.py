"""QPM do FPAS: modelo de projeção trimestral de economia aberta para o Brasil.

Submódulos: `modelo` (equações e calibração), `motor` (solução, filtro e
projeção), `dados` (coleta e base trimestral), `rodada` (rodada automática e
vintages), `congelar` (projeção da casa), `avaliar` (avaliação ex post),
`relatorio` (relatório da rodada) e `publicar` (dados do painel).
"""
def chave_vintage(nome: str):
    """Chave de ordenação dos nomes de vintage.

    As vintages se chamam pela data (``AAAA-MM-DD``) e, quando há mais de uma no
    mesmo dia, recebem sufixo numérico (``-2``, ``-3``...). A ordem alfabética
    põe ``-10`` antes de ``-2``; esta chave ordena pela data e pelo número.

    Parameters
    ----------
    nome : str
        Nome da vintage, por exemplo ``"2026-12-14-10"``.

    Returns
    -------
    tuple of (str, int)
        Data (``AAAA-MM-DD``) e número da vintage no dia (1 quando não há sufixo).

    Examples
    --------
    >>> sorted(["2026-12-14-10", "2026-12-14", "2026-12-14-2"], key=chave_vintage)
    ['2026-12-14', '2026-12-14-2', '2026-12-14-10']
    """
    data, sufixo = nome[:10], nome[11:]
    return (data, int(sufixo) if sufixo.isdigit() else 1)

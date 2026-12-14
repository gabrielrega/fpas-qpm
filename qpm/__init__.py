def chave_vintage(nome: str):
    """Ordem das vintages: data e, no mesmo dia, o sufixo numérico
    ("2026-12-14" < "2026-12-14-2" < "2026-12-14-10")."""
    data, sufixo = nome[:10], nome[11:]
    return (data, int(sufixo) if sufixo.isdigit() else 1)

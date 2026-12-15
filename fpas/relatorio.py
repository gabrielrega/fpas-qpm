"""Relatório padrão de uma edição de satélite, para uso independente.

Gera, a partir da ficha e da edição, um relatório em Markdown e uma página
HTML imprimível (Padrão Macro: vírgula decimal, fonte e data nas tabelas), os
gráficos em PNG e um CSV por tabela. Nada aqui é específico de um satélite.
"""
from __future__ import annotations

import base64
import csv
import html
import io
from pathlib import Path

import markdown


def numero(v, d=2):
    """Número no padrão brasileiro.

    Parameters
    ----------
    v : object
        Valor; não numéricos voltam como texto e ``None`` como ``"–"``.
    d : int, default 2
        Casas decimais.

    Returns
    -------
    str
        Texto formatado.
    """
    if v is None:
        return "–"
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    if v != v:  # NaN
        return "–"
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _dec(t, j):
    d = t.get("decimais")
    if isinstance(d, list):
        return d[j] if j < len(d) and d[j] is not None else 2
    return 2 if d is None else d


def tabela_md(t):
    """Tabela da edição em Markdown.

    Parameters
    ----------
    t : dict
        Tabela (`fpas.satelite.tabela`).

    Returns
    -------
    str
        Tabela Markdown com título e nota.
    """
    linhas = [f"**{t['titulo']}**", "", "| " + " | ".join(t["colunas"]) + " |",
              "|" + "|".join("---" for _ in t["colunas"]) + "|"]
    for l in t["linhas"]:
        linhas.append("| " + " | ".join(numero(v, _dec(t, j)) for j, v in enumerate(l)) + " |")
    if t.get("nota"):
        linhas += ["", f"*{t['nota']}*"]
    return "\n".join(linhas)


def grafico_png(g):
    """Desenha um gráfico da edição em PNG.

    Parameters
    ----------
    g : dict
        Gráfico (`fpas.satelite.grafico`).

    Returns
    -------
    bytes or None
        Imagem PNG, ou ``None`` sem matplotlib.
    """
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=130)
    x = list(range(len(g["x"])))
    cores = ["#1b2127", "#c2571a", "#2f6fa8", "#23845a", "#7d5fb0", "#9aa0a3"]
    for i, s in enumerate(g["series"]):
        cor = s.get("cor") or cores[i % len(cores)]
        y = [float("nan") if v is None else v for v in s["valores"]]
        if s.get("inferior") and s.get("superior"):
            lo = [float("nan") if v is None else v for v in s["inferior"]]
            hi = [float("nan") if v is None else v for v in s["superior"]]
            ax.fill_between(x, lo, hi, color=cor, alpha=0.15, linewidth=0)
        estilo = s.get("estilo", "linha")
        if estilo == "barras":
            ax.bar(x, y, color=cor, label=s["nome"], width=0.8)
        else:
            ax.plot(x, y, color=cor, label=s["nome"], linewidth=1.6,
                    linestyle="--" if estilo == "tracejado" else "-",
                    marker="o" if estilo == "pontos" else None, markersize=3)
    passo = max(1, len(x) // 8)
    ax.set_xticks(x[::passo])
    ax.set_xticklabels([str(r) for r in g["x"][::passo]], fontsize=8)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", color="#e3e1d9", linewidth=0.8)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.set_title(g["titulo"] + (f" ({g['unidade']})" if g.get("unidade") else ""), fontsize=10, loc="left")
    if len(g["series"]) > 1:
        ax.legend(fontsize=8, frameon=False, ncol=min(4, len(g["series"])))
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


CSS = """body{font-family:Inter,system-ui,sans-serif;max-width:860px;margin:32px auto;padding:0 20px;color:#1b2127;line-height:1.5}
h1{font-size:24px;margin:0 0 4px}h2{font-size:17px;margin-top:28px;border-bottom:1px solid #e3e1d9;padding-bottom:4px}
.sub{color:#66707a;font-size:13px}table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0;font-variant-numeric:tabular-nums}
th,td{padding:4px 8px;border-bottom:1px solid #e3e1d9;text-align:right}th:first-child,td:first-child{text-align:left}
th{color:#66707a;font-weight:600}em{color:#66707a;font-size:12px}img{max-width:100%}
.selo{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;font-weight:600;background:#e8f4ed;color:#23845a}
.selo.nao_passa{background:#fdf1f0;color:#b3261e}.selo.premissa{background:#f5f4ef;color:#66707a}
@media print{body{margin:0}}"""


def montar(ficha, ed, imagens=None):
    """Texto Markdown do relatório da edição.

    Parameters
    ----------
    ficha : dict
        Ficha do satélite.
    ed : dict
        Edição.
    imagens : dict, optional
        Nome do arquivo PNG de cada gráfico, por chave do gráfico.

    Returns
    -------
    str
        Relatório em Markdown.
    """
    imagens = imagens or {}
    status = {"passa": "passa na avaliação", "nao_passa": "não passa na avaliação",
              "premissa": "premissa, sem avaliação fora da amostra"}
    av = ed.get("avaliacao") or {}
    L = [f"# {ficha['nome']}", "",
         f"<span class='sub'>Edição {ed['edicao']} · {ed['modo']}"
         + (f" (casa: {ed['casa']})" if ed.get("casa") else "")
         + f" · {ed.get('origem') or ''} · gerada em {ed['gerado_em'][:16].replace('T', ' ')} UTC</span>", "",
         f"> {ficha['pergunta']}", ""]
    if ed["resumo"]:
        L += ["## Destaques", ""] + [f"- {r}" for r in ed["resumo"]] + [""]
    for g in ed["graficos"]:
        if g["chave"] in imagens:
            L += [f"![{g['titulo']}]({imagens[g['chave']]})", ""]
            if g.get("nota"):
                L += [f"*{g['nota']}*", ""]
    if ed["tabelas"]:
        L += ["## Resultados", ""]
        for t in ed["tabelas"]:
            L += [tabela_md(t), ""]
    if ed["sugestoes"]:
        L += ["## Sugestões para o QPM", "", "| Variável | Trimestre | Valor | Banda de 90% | Detalhe |", "|---|---|---|---|---|"]
        for s in ed["sugestoes"]:
            b = s.get("banda")
            L.append(f"| {s['var']} | {s['trimestre']} | {numero(s['valor'])} | "
                     f"{numero(b[0]) + ' a ' + numero(b[1]) if b else '–'} | {s.get('detalhe') or ''} |")
        L.append("")
    L += ["## Avaliação", "", f"<span class='selo {av.get('status', 'premissa')}'>{status.get(av.get('status'), '')}</span> "
          f"Critério: {av.get('criterio', '')}", ""]
    if av.get("tabela"):
        L += [tabela_md(av["tabela"]), ""]
    L += ["## Método", "", ficha["metodo"].strip(), ""]
    if ed.get("avisos"):
        L += ["## Avisos", ""] + [f"- {a}" for a in ed["avisos"]] + [""]
    if ed.get("fontes"):
        L += ["## Fontes", ""] + [f"- **{k}**: {v}" for k, v in ed["fontes"].items()] + [""]
    if ed.get("informacao"):
        L += ["## Conjunto de informação", "", "| Série | Último dado | Observações |", "|---|---|---|"]
        L += [f"| {k} | {v.get('ultimo')} | {v.get('n')} |" for k, v in ed["informacao"].items()] + [""]
    L.append(f"*FPAS · satélite {ficha['chave']} · só dados públicos.*")
    return "\n".join(L) + "\n"


def gerar(ficha, ed, destino):
    """Grava o relatório da edição: Markdown, HTML, PNG e CSV.

    Parameters
    ----------
    ficha : dict
        Ficha do satélite.
    ed : dict
        Edição.
    destino : pathlib.Path
        Pasta de saída. Grava ``relatorio.md``, ``relatorio.html``,
        ``grafico-<n>.png`` e ``tabela-<n>.csv``.
    """
    destino = Path(destino)
    imagens, embutidas = {}, {}
    for i, g in enumerate(ed["graficos"], 1):
        png = grafico_png(g)
        if png:
            nome = f"grafico-{i}.png"
            (destino / nome).write_bytes(png)
            imagens[g["chave"]] = nome
            embutidas[nome] = "data:image/png;base64," + base64.b64encode(png).decode()
    for i, t in enumerate(ed["tabelas"], 1):
        with open(destino / f"tabela-{i}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(t["colunas"])
            for l in t["linhas"]:
                w.writerow([numero(v, _dec(t, j)) if isinstance(v, (int, float)) else v for j, v in enumerate(l)])
    md = montar(ficha, ed, imagens)
    (destino / "relatorio.md").write_text(md)
    corpo = markdown.markdown(md, extensions=["tables"])
    for nome, uri in embutidas.items():
        corpo = corpo.replace(f'src="{nome}"', f'src="{uri}"')
    pagina = (f"<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'>"
              f"<meta name='viewport' content='width=device-width, initial-scale=1'>"
              f"<title>{html.escape(ficha['nome'])} · {html.escape(str(ed['edicao']))}</title>"
              f"<style>{CSS}</style></head><body>{corpo}</body></html>")
    (destino / "relatorio.html").write_text(pagina)

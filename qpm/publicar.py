"""Monta site/data a partir das vintages e das rodadas congeladas.

Uso: ``python -m qpm.publicar``
Roda no deploy do GitHub Pages; site/data não vai para o repositório.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from fpas.satelite import TEMAS, ler_ficha

from . import chave_vintage

RAIZ = Path(__file__).resolve().parent.parent


def main():
    """Monta ``site/data`` para o GitHub Pages.

    Copia os estados das vintages, os resultados, relatórios e Focus das rodadas
    congeladas e a última saída de cada satélite; recalcula a avaliação ex post
    e grava ``indice.json``. ``site/data`` não vai para o repositório.
    """
    destino = RAIZ / "site" / "data"
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "vintages").mkdir(parents=True)
    (destino / "rodadas").mkdir(parents=True)

    vintages = sorted((p.name for p in (RAIZ / "vintages").iterdir()
                       if (p / "estado.json").exists()), key=chave_vintage) if (RAIZ / "vintages").exists() else []
    for v in vintages:
        shutil.copy(RAIZ / "vintages" / v / "estado.json", destino / "vintages" / f"{v}.json")

    rodadas = []
    pasta = RAIZ / "rodadas"
    for r in sorted(pasta.glob("*.resultado.json")) if pasta.exists() else []:
        d = json.loads(r.read_text())
        shutil.copy(r, destino / "rodadas" / r.name)
        rel = r.with_name(r.name.replace(".resultado.json", ".relatorio.html"))
        if rel.exists():
            shutil.copy(rel, destino / "rodadas" / rel.name)
        # Focus guardado no congelamento: a interface compara casa × base × mercado
        foc = r.with_name(r.name.replace(".resultado.json", ".focus.json"))
        if foc.exists():
            shutil.copy(foc, destino / "rodadas" / foc.name)
        rodadas.append({"arquivo": r.name, "rodada": d.get("rodada"), "autor": d.get("autor"),
                        "base_vintage": d.get("base_vintage"), "congelado_em": d.get("congelado_em"),
                        "n_tunes": len(d.get("tunes", [])),
                        "relatorio": rel.name if rel.exists() else None,
                        "focus": foc.name if foc.exists() else None})
    rodadas.sort(key=lambda r: r["congelado_em"] or "")

    # Satélites: ficha, última edição (e a condicionada), histórico e relatório
    satelites = []
    for ficha_f in sorted((RAIZ / "satelites").glob("*/ficha.toml")):
        pasta = ficha_f.parent
        try:
            ficha = ler_ficha(pasta)
        except Exception as e:  # noqa: BLE001  (um satélite com ficha ruim não derruba a publicação)
            print(f"satélite {pasta.name}: ficha inválida ({e})")
            continue
        dest = destino / "satelites" / ficha["chave"]
        dest.mkdir(parents=True)
        (dest / "ficha.json").write_text(json.dumps(ficha, ensure_ascii=False))
        info = {k: ficha.get(k) for k in ("chave", "nome", "tema", "pergunta", "modos", "frequencia", "horizonte", "skill")}
        info["edicoes"] = {}
        for modo in ("independente", "condicionado"):
            sub = pasta / "saida" / ("condicionado" if modo == "condicionado" else "")
            if not (sub / "ultima.json").exists():
                continue
            d = dest / modo
            d.mkdir()
            for nome in ("ultima.json", "edicoes.json", "relatorio.html", "relatorio.md"):
                if (sub / nome).exists():
                    shutil.copy(sub / nome, d / nome)
            info["edicoes"][modo] = True
        satelites.append(info)

    # Avaliação ex post das rodadas (recalculada a cada publicação)
    (destino / "avaliacoes").mkdir(parents=True)
    try:
        from .avaliar import avaliar_todas, resumo_satelites
        todas = avaliar_todas(RAIZ)
        for a in todas:
            (destino / "avaliacoes" / a["arquivo"].replace(".resultado.json", ".json")).write_text(
                json.dumps(a, ensure_ascii=False))
        uso = resumo_satelites([l for a in todas for l in a.get("satelites", [])])
        (destino / "avaliacoes" / "satelites.json").write_text(json.dumps(uso, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001  (a avaliação não pode derrubar a publicação)
        print(f"avaliação ex post falhou: {e}")

    indice = {"vintages": vintages, "satelites": satelites, "temas": list(TEMAS), "ultima_vintage": vintages[-1] if vintages else None,
              "rodadas": rodadas, "casa": rodadas[-1]["arquivo"] if rodadas else None}
    (destino / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1))
    print(f"site/data: {len(vintages)} vintages, {len(rodadas)} rodadas")


if __name__ == "__main__":
    main()

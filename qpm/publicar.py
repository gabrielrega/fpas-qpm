"""Monta site/data a partir das vintages e das rodadas congeladas.

Uso: ``python -m qpm.publicar``
Roda no deploy do GitHub Pages; site/data não vai para o repositório.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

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

    # Satélites: última saída de cada um
    (destino / "satelites").mkdir(parents=True)
    satelites = []
    for f in sorted((RAIZ / "satelites").glob("*/saida/ultima.json")):
        nome = f.parent.parent.name
        shutil.copy(f, destino / "satelites" / f"{nome}.json")
        satelites.append(nome)

    # Avaliação ex post das rodadas (recalculada a cada publicação)
    (destino / "avaliacoes").mkdir(parents=True)
    try:
        from .avaliar import avaliar_todas
        for a in avaliar_todas(RAIZ):
            (destino / "avaliacoes" / a["arquivo"].replace(".resultado.json", ".json")).write_text(
                json.dumps(a, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001  (a avaliação não pode derrubar a publicação)
        print(f"avaliação ex post falhou: {e}")

    indice = {"vintages": vintages, "satelites": satelites, "ultima_vintage": vintages[-1] if vintages else None,
              "rodadas": rodadas, "casa": rodadas[-1]["arquivo"] if rodadas else None}
    (destino / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1))
    print(f"site/data: {len(vintages)} vintages, {len(rodadas)} rodadas")


if __name__ == "__main__":
    main()

"""Satélite de PIB do FPAS: nowcast do PIB do primeiro trimestre sem PIB
divulgado, por bridge equations (pipeline da skill nowcast-pib-trimestral),
e sugestão de tune para o QPM.

Uso: ``python -m satelites.pib.rodar [--forcar]``

Edição nova quando muda o conjunto de informação (trimestre-alvo ou meses
divulgados de IBC-Br, PIM e PMC), salvo com --forcar. Nada entra sozinho no
QPM: a interface mostra a sugestão e o analista decide se aplica.

Saída (satelites/pib/saida/ultima.json e <alvo>-m<meses>.json):
- nowcast por modelo (QoQ dessazonalizado, banda de 90%), modelo preferido
  (menor RMSE ex-COVID no conjunto de informação atual) e a/a sobre índice SA;
- sugestão: PIB tri anualizado (DLA_GDP) do trimestre-alvo pelo modelo preferido;
- avaliação: RMSE pseudo-OOS ex-COVID por modelo em m atual e m = 3, e DM contra AR(1).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

from . import pib_modelo as pm

PASTA = Path(__file__).resolve().parent / "saida"


def _tri(rotulo: str) -> str:
    """'2026T4' -> '2026Q4' (rótulo dos trimestres do QPM)."""
    return rotulo.replace("T", "Q")


def main(argv=None):
    """Roda o nowcast do PIB e grava ``satelites/pib/saida``.

    Edição nova quando muda o trimestre-alvo ou os meses divulgados de IBC-Br,
    PIM e PMC, salvo com ``--forcar``. A sugestão é o PIB tri anualizado
    (``DLA_GDP``, % a.a.) do modelo de menor RMSE ex-COVID no conjunto de
    informação atual.

    Parameters
    ----------
    argv : list of str, optional
        ``--forcar``.

    Returns
    -------
    int
        Código de saída.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--forcar", action="store_true")
    a = ap.parse_args(argv)

    tmp = Path(tempfile.mkdtemp())
    sys.argv = ["pib_modelo", "--saida", str(tmp)]
    pm.main()
    R = json.loads((tmp / "resultados.json").read_text())

    chave = {"alvo": R["alvo"], "meses_disp": R["meses_disp"]}
    ultima = PASTA / "ultima.json"
    if ultima.exists() and not a.forcar and json.loads(ultima.read_text()).get("chave") == chave:
        print(f"sem informação nova para {R['alvo']} (meses {R['meses_disp']}); nada a gravar")
        return 0

    pref = R["modelo_preferido"]
    m_ref = max(R["m_atual"], 1)
    qoq = R["nowcast"][pref]["pib_qoq"]
    anual = ((1 + qoq / 100) ** 4 - 1) * 100

    met = R["metricas_oos"]
    modelos = list(R["nowcast"])
    aval = {}
    for mod in modelos:
        aval[mod] = {
            "rmse_m_atual": met[f"{mod}|m={m_ref}"]["ex-COVID"]["RMSE"],
            "rmse_m3": met[f"{mod}|m=3"]["ex-COVID"]["RMSE"],
            "dm_m_atual": (R["diebold_mariano_vs_AR1"].get(f"{mod}|m={m_ref}") or {}).get("ex-COVID"),
        }
    aprovado = aval[pref]["rmse_m_atual"] <= aval["AR(1)"]["rmse_m_atual"]

    meses = ", ".join(f"{k.upper()} {v}/3" for k, v in R["meses_disp"].items())
    out = {
        "modelo": "Nowcast do PIB por bridge equations (IBC-Br, PIM e PMC dessazonalizados)",
        "nome": "PIB",
        "chave": chave,
        "origem": f"{R['alvo']}, {R['m_atual']}/3 meses",
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "alvo": _tri(R["alvo"]),
        "m_atual": R["m_atual"],
        "meses_disp": R["meses_disp"],
        "ultimo_pib": R["ultimo_pib"],
        "nowcast": R["nowcast"],
        "modelo_preferido": pref,
        "nowcast_yoy_sa": R["nowcast_yoy_sa"],
        "focus": R["focus"],
        "indicadores_alvo_qoq": R["indicadores_alvo_qoq"],
        "ragged_edge": R["ragged_edge"],
        "avaliacao": {"por_modelo": aval, "aprovado": aprovado,
                      "criterio": "modelo preferido com RMSE ex-COVID ≤ AR(1) no conjunto de informação atual"},
        "teste_sazonalidade": R["teste_sazonalidade"],
        "avisos": R["avisos"],
        "amostra": R["amostra"],
        "sugestoes": [{
            "var": "DLA_GDP", "trimestre": _tri(R["alvo"]), "valor": round(anual, 3),
            "fonte": f"satélite PIB ({pref}), {R['alvo']}",
            "meses": f"QoQ {qoq:+.2f}%; {meses}",
        }],
    }
    PASTA.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(out, ensure_ascii=False, indent=1, default=str)
    ultima.write_text(texto)
    (PASTA / f"{R['alvo']}-m{R['m_atual']}.json").write_text(texto)
    print(f"satélite PIB: {R['alvo']}, m = {R['m_atual']}, {pref} {qoq:+.2f}% QoQ "
          f"({anual:.2f}% anualizado), aprovado={aprovado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

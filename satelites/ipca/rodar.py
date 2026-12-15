"""Satélite de IPCA do FPAS: roda a projeção mensal bottom-up (livres por grupo
+ administrados) e publica sugestões de tune trimestrais para o QPM.

Uso: ``python -m satelites.ipca.rodar [--cache DIR] [--forcar]``

Edição mensal: só grava saída nova quando sai um IPCA novo (muda a origem),
salvo com --forcar. Nada entra sozinho no QPM: a interface mostra as
sugestões e o analista decide se aplica.

Saída (satelites/ipca/saida/ultima.json e <origem>.json):
- trimestres: IPCA cheio e núcleo (industriais + serviços), tri anualizados e
  dessazonalizados, nas mesmas definições das séries observadas pelo QPM; o
  não-núcleo (alimentação no domicílio + administrados) sai por diferença.
- mensal: projeção por grupo; anual: IPCA, livres e administrados no ano.
- avaliacao: RMSE pseudo-OOS contra sazonal ingênuo, modelo direto e Focus.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from qpm import dados
from qpm import modelo as M

from . import ipca_modelo as im

PASTA = Path(__file__).resolve().parent / "saida"
CACHE_SA = Path(__file__).resolve().parents[2] / "dados" / "cache" / "ipca_sa.csv"
N_TRIMESTRES = 2  # trimestres à frente com algum mês projetado


def _anual(x):
    """Variações mensais (%) -> trimestre anualizado (%)."""
    return float((np.prod(1 + np.asarray(x) / 100) ** 4 - 1) * 100)


def _log(v):
    return 100 * np.log1p(v / 100)


def fatores_ipca(ipca: pd.Series):
    """Fatores sazonais do IPCA cheio.

    Usa os fatores implícitos no dessazonalizado do IBGE (bruto − dessazonalizado,
    média dos últimos 5 anos), como no QPM. Sem a série do IBGE em cache, usa os
    do pipeline (`qpm.dados.fatores_sazonais`).

    Parameters
    ----------
    ipca : pandas.Series
        IPCA, variação mensal, %, sem ajuste.

    Returns
    -------
    fatores : pandas.Series
        Fator por mês do ano (1 a 12), p.p. da variação mensal.
    sa : pandas.Series or None
        IPCA dessazonalizado do IBGE, variação mensal, %, quando disponível.
    descricao : str
        Origem dos fatores, para o registro da saída.
    """
    if CACHE_SA.exists():
        sa = pd.read_csv(CACHE_SA, parse_dates=["data"]).set_index("data")["valor"]
        dif = (ipca - sa).dropna()
        dif = dif[dif.index >= dif.index.max() - pd.DateOffset(years=5)]
        return dif.groupby(dif.index.month).mean(), sa, "fatores implícitos do IBGE (SIDRA 118)"
    return dados.fatores_sazonais(ipca), None, "fatores do pipeline (SIDRA indisponível)"


def trimestralizar(df: pd.DataFrame, mensal: pd.DataFrame):
    """Passa a projeção mensal para os trimestres do QPM.

    Junta observado e projetado, dessazonaliza e anualiza cada trimestre nas
    mesmas definições das séries que o QPM observa. O não-núcleo sai por
    diferença: ``DLA_CPIN = (DLA_CPI − w_x·DLA_CPIX) / (1 − w_x)``, em taxa
    contínua.

    Parameters
    ----------
    df : pandas.DataFrame
        Base mensal do satélite (variações mensais em %, sem ajuste), até a
        origem.
    mensal : pandas.DataFrame
        Projeção mensal por grupo e do IPCA, %.

    Returns
    -------
    linhas : list of dict
        Um trimestre por linha, desde o último totalmente observado até
        `N_TRIMESTRES` trimestres com algum mês projetado: ``DLA_CPI``,
        ``DLA_CPIX`` e ``DLA_CPIN`` (tri anualizado, dessazonalizado, % a.a.),
        meses e quantos foram projetados.
    descricao : str
        Origem dos fatores sazonais do IPCA cheio.
    """
    origem = df.index[-1]

    def serie(c):
        h = df[c].dropna()
        p = mensal[c]
        return pd.concat([h, p[~p.index.isin(h.index)]]).sort_index()

    grupos = {g: serie(g) for g in ["alim", "ind", "serv", "adm"]}
    ipca = serie("ipca")

    # Núcleo: mesmos pesos e mesmos fatores sazonais da série que o QPM observa
    nuc_hist = dados.composto({g: df[g] for g in M.NUCLEO}, M.NUCLEO)
    fx = dados.fatores_sazonais(nuc_hist)
    nuc = dados.composto(grupos, M.NUCLEO)
    nuc_sa = nuc - nuc.index.month.map(fx).values

    fi, sa_ibge, desc_sa = fatores_ipca(df["ipca"])
    ipca_sa = ipca - ipca.index.month.map(fi).values
    if sa_ibge is not None:  # meses já divulgados: dessazonalizado oficial
        comum = ipca_sa.index.intersection(sa_ibge.index)
        ipca_sa.loc[comum] = sa_ibge.loc[comum]

    w = M.PARAMETROS["w_x"]
    q0 = origem.to_period("Q")
    linhas = []
    q = q0 - 1
    while len([l for l in linhas if l["meses_projetados"] > 0]) < N_TRIMESTRES:
        meses = pd.period_range(q.start_time, q.end_time, freq="M").to_timestamp()
        if not all(m in ipca_sa.index and m in nuc_sa.index for m in meses):
            break
        cpi = _anual(ipca_sa.loc[meses])
        cpix = _anual(nuc_sa.loc[meses])
        cpin_log = (_log(cpi) - w * _log(cpix)) / (1 - w)
        proj = [m > origem for m in meses]
        linhas.append({
            "trimestre": str(q),
            "DLA_CPI": round(cpi, 3),
            "DLA_CPIX": round(cpix, 3),
            "DLA_CPIN": round(float(np.expm1(cpin_log / 100) * 100), 3),
            "meses": ", ".join(f"{m:%m/%y} {'proj' if p else 'obs'}" for m, p in zip(meses, proj)),
            "meses_projetados": int(sum(proj)),
        })
        q += 1
    return linhas, desc_sa


def main(argv=None):
    """Roda o satélite de IPCA e grava ``satelites/ipca/saida``.

    Só grava edição nova quando sai um IPCA novo (muda a origem), salvo com
    ``--forcar``. A avaliação considera o satélite aprovado quando o bottom-up
    bate o sazonal ingênuo em h = 1 e h = 3 (RMSE mensal, ex-COVID).

    Parameters
    ----------
    argv : list of str, optional
        ``--cache DIR`` e ``--forcar``.

    Returns
    -------
    int
        Código de saída.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="")
    ap.add_argument("--forcar", action="store_true")
    a = ap.parse_args(argv)

    tmp = Path(tempfile.mkdtemp())
    sys.argv = ["ipca_modelo", "--saida", str(tmp)] + (["--cache", a.cache] if a.cache else [])
    im.main()
    R = json.loads((tmp / "resultados.json").read_text())

    ultima = PASTA / "ultima.json"
    if ultima.exists() and not a.forcar and json.loads(ultima.read_text())["origem"] == R["origem"]:
        print(f"sem IPCA novo desde {R['origem']}; nada a gravar")
        return 0

    df = pd.read_pickle(tmp / "base.pkl")
    mensal = pd.DataFrame(R["mensal"]).T
    mensal.index = pd.to_datetime(mensal.index + "-01")
    mensal = mensal.astype(float)
    tri, desc_sa = trimestralizar(df, mensal)

    rm = R["rmse_mensal"]
    aval = {h: {m: rm[h][m]["ex_covid"] for m in ["bottom_up", "direto", "sazonal", "focus"]}
            | {"focus_amostra_comum": rm[h]["focus"]["comum_focus"],
               "bottom_up_amostra_comum": rm[h]["bottom_up"]["comum_focus"]}
            for h in ["1", "3", "6"] if h in rm}
    aprovado = all(aval[h]["bottom_up"] < aval[h]["sazonal"] for h in ["1", "3"])

    sugestoes = []
    for l in tri:
        if l["meses_projetados"] == 0 and l["trimestre"] != tri[-1]["trimestre"]:
            fonte = "IPCA divulgado"
        else:
            fonte = f"satélite IPCA bottom-up, origem {R['origem']}"
        for v in ["DLA_CPI", "DLA_CPIX"]:
            sugestoes.append({"var": v, "trimestre": l["trimestre"], "valor": l[v],
                              "fonte": fonte, "meses": l["meses"]})

    out = {
        "modelo": "IPCA bottom-up (alimentação no domicílio, industriais, serviços e administrados)",
        "nome": "IPCA",
        "origem": R["origem"],
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "trimestres": tri,
        "sugestoes": sugestoes,
        "mensal": {k: {c: v.get(c) for c in ["ipca", "livres", "adm", "alim", "ind", "serv", "focus"]}
                   for k, v in R["mensal"].items()},
        "anual": R["anual"],
        "focus_data": R["focus_data"],
        "avaliacao": {"rmse_mensal_ex_covid": aval, "aprovado": aprovado,
                      "criterio": "bate o sazonal ingênuo em h = 1 e h = 3 (RMSE mensal, ex-COVID)",
                      "dm": R["dm_mensal_ex_covid"]},
        "pesos": R["pesos_T1"],
        "delta_ancora_pp_mes": R["delta_ancora_pp_mes"],
        "checagem": R["checagem"],
        "eventos": R["eventos"],
        "dessazonalizacao": {"ipca": desc_sa, "nucleo": "fatores do pipeline (qpm.dados.fatores_sazonais)"},
    }
    PASTA.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(out, ensure_ascii=False, indent=1, default=str)
    ultima.write_text(texto)
    (PASTA / f"{R['origem']}.json").write_text(texto)
    print(f"satélite IPCA: origem {R['origem']}, {len(sugestoes)} sugestões, aprovado={aprovado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

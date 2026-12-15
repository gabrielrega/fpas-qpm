"""Satélite Copom do FPAS: probabilidades das próximas decisões e Selic média
por trimestre, no contrato comum dos satélites (`fpas.satelite`).

Uso: ``python -m satelites.copom.rodar [--modo independente|condicionado] [--casa ARQ] [--saida DIR] [--cache ARQ] [--forcar]``

- Independente: expectativa de inflação e atividade constantes nos valores
  de hoje.
- Condicionado: expectativa de inflação e atividade tiradas da projeção da
  casa vigente.

Edição nova a cada semana de Focus, a cada reunião do Copom ou, no modo
condicionado, a cada casa nova, salvo com ``--forcar``.
"""
from __future__ import annotations

import pickle
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from fpas import avaliacao as fav
from fpas import dados as fdados
from fpas import satelite as fs

from . import copom_modelo as cm
from . import ponte

PASTA_SAT = Path(__file__).resolve().parent
N_REUNIOES = 8
"""Reuniões projetadas."""
N_TRIMESTRES = 4
"""Trimestres com sugestão de Selic média (o corrente e os três seguintes)."""


def _br(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def _pp(v):
    return ("+" if v > 0 else "−" if v < 0 else "") + _br(abs(v)) + " p.p." if abs(v) > 1e-9 else "manutenção"


def cenario_da_casa(casa, datas, meta_inf):
    """Regressores exógenos e expectativa de inflação a partir da casa.

    Parameters
    ----------
    casa : dict
        Resultado congelado (``projecao`` e ``trimestres_proj``).
    datas : list of pandas.Timestamp
        Datas das reuniões futuras.
    meta_inf : pandas.Series
        Meta de inflação anual (SGS 13521).

    Returns
    -------
    cenario : list of dict
        ``exp_gap`` e ``ativ`` por reunião.
    f12 : list of float
        Expectativa de inflação 12 meses por reunião: o IPCA 12 meses da casa
        quatro trimestres depois do trimestre da reunião, %.
    """
    tri = casa["trimestres_proj"]
    p = casa["projecao"]
    cen, f12 = [], []
    for d in datas:
        q = pd.Period(d, freq="Q")
        i = min(max(tri.index(str(q)) if str(q) in tri else 0, 0), len(tri) - 1)
        j = min(i + 4, len(tri) - 1)
        f = float(p["D4L_CPI"][j])
        f12.append(f)
        cen.append({"exp_gap": f - cm._meta_inflacao(meta_inf, d), "ativ": float(p["D4L_GDP"][i])})
    return cen, f12


def editar(R, ficha, modo, casa_nome=None):
    """Monta a edição a partir dos resultados.

    Parameters
    ----------
    R : dict
        Resultados de `calcular`.
    ficha : dict
        Ficha do satélite.
    modo : str
        Modo da edição.
    casa_nome : str, optional
        Resultado congelado usado no modo condicionado.

    Returns
    -------
    dict
        Edição no formato comum (`fpas.satelite.edicao`).
    """
    am, sim, datas, fut = R["amostra"], R["sim"], R["datas"], R["futuras"]
    ult = am.iloc[-1]
    metas = sim["metas"]
    lo, hi = np.percentile(metas, [5, 95], axis=0)
    media = metas.mean(0)
    mediana = np.round(np.median(metas, axis=0) / 0.25) * 0.25
    focus = R["focus_futuras"]

    prox = sorted(sim["prob_primeira"].items())
    tab_prox = fs.tabela(f"Próxima reunião ({fut[0]}, por volta de {datas[0]:%d/%m/%Y})", ["Decisão", "Probabilidade (%)"],
                         [[_pp(k), round(100 * v, 1)] for k, v in prox if v >= 0.005],
                         f"Decisão anterior: {_pp(ult['delta'])}. Focus: {_pp(focus.get(fut[0], np.nan) - R['meta0']) if fut[0] in focus else 'sem mediana'}.", 1, "proxima")
    linhas = []
    ant = R["meta0"]
    for k, r in enumerate(fut[:N_REUNIOES]):
        linhas.append([r, f"{datas[k]:%d/%m/%Y}", _pp(float(mediana[k] - ant)), float(mediana[k]),
                       round(float(media[k]), 2), f"{_br(lo[k])} a {_br(hi[k])}", focus.get(r)])
        ant = mediana[k]
    tab_traj = fs.tabela("Trajetória da meta Selic", ["Reunião", "Data aproximada", "Decisão (mediana)", "Meta mediana",
                                                     "Meta média", "Faixa de 90%", "Focus"],
                         linhas, "% a.a. Datas futuras espaçadas de 45,5 dias. Mediana, média e faixa de 4.000 cadeias de decisões "
                                 "simuladas (mediana arredondada a 0,25 p.p.). Focus: mediana mais recente.", 2, "trajetoria")
    tab_tri = fs.tabela("Selic efetiva média por trimestre (para o QPM)", ["Trimestre", "Média (% a.a.)", "Faixa de 90%"],
                        [[q.replace("Q", "T"), round(float(R["medias"][:, j].mean()), 2),
                          f"{_br(np.percentile(R['medias'][:, j], 5))} a {_br(np.percentile(R['medias'][:, j], 95))}"]
                         for j, q in enumerate(R["trimestres"])],
                        "Meta observada até hoje e simulada depois, menos 0,11 p.p. (diferença média entre meta e efetiva).", 2, "trimestres")
    tab_coef = fs.tabela("Probit ordenado: coeficientes", ["Regressor", "Coeficiente (padronizado)", "z", "Valor hoje"],
                         [c + [round(float(R["x0"][c[0]]), 2)] for c in R["modelo"].coeficientes()],
                         f"{len(am)} reuniões, {am['reuniao'].iloc[0]} a {ult['reuniao']}. Coeficiente positivo: acelera as altas "
                         "(ou desacelera os cortes).", 3, "coeficientes")

    # gráfico: meta por reunião (últimos 3 anos) e projeção
    hist = am[am["data"] >= am["data"].iloc[-1] - pd.Timedelta(days=3 * 365)]
    x = list(hist["reuniao"]) + fut[:N_REUNIOES]
    nh = len(hist)
    vazio = [None] * N_REUNIOES
    g = fs.grafico("Meta Selic por reunião", x, [
        {"nome": "realizada", "valores": [float(v) for v in hist["meta_depois"]] + vazio},
        {"nome": "média simulada", "valores": [None] * (nh - 1) + [float(hist["meta_depois"].iloc[-1])] + [round(float(v), 2) for v in media],
         "cor": "#c2571a", "inferior": [None] * nh + [round(float(v), 2) for v in lo], "superior": [None] * nh + [round(float(v), 2) for v in hi]},
        {"nome": "mediana simulada", "valores": [None] * nh + [float(v) for v in mediana], "estilo": "pontos", "cor": "#7d5fb0"},
        {"nome": "Focus", "valores": [None] * nh + [focus.get(r) for r in fut[:N_REUNIOES]], "estilo": "tracejado", "cor": "#9aa0a3"},
    ], "% a.a.", "Faixa de 90% das trajetórias simuladas.", chave="meta")

    mt, m1 = R["metricas_traj"], R["metricas_1"]
    passa = mt[1]["probit"] <= mt[1]["repete"] and mt[4]["probit"] <= mt[4]["repete"]
    avaliacao = fav.resumo(ficha["criterio"], "passa" if passa else "nao_passa",
                           [[f"{h} {'reunião' if h == 1 else 'reuniões'}", v["probit"], v["repete"], v["manutencao"], v["focus"]] for h, v in mt.items()],
                           ["Horizonte", "Probit", "Repete a última decisão", "Manutenção", "Focus"], "RMSE da meta Selic, p.p.",
                           f"Pseudo-fora da amostra desde 2014, janela expansiva, {m1['probit']['n']} reuniões. Focus na data da reunião de origem. "
                           f"Uma reunião à frente, a decisão mais provável acerta {round(100 * m1['probit_modal']['acerto'])}% das vezes "
                           f"(repetir a última: {round(100 * m1['repete']['acerto'])}%; Focus na véspera: {round(100 * m1['focus']['acerto'])}%).")

    p1 = max(sim["prob_primeira"].items(), key=lambda kv: kv[1])
    resumo = [f"Próxima reunião ({fut[0]}): {_pp(p1[0])} com {round(100 * p1[1])}% de probabilidade",
              f"Meta mediana de {_br(mediana[-1])}% depois da {fut[N_REUNIOES - 1]} (média simulada {_br(media[-1])}%, "
              f"faixa de 90% de {_br(lo[-1])} a {_br(hi[-1])})",
              f"Selic efetiva média de {_br(R['medias'][:, 1].mean())}% em {R['trimestres'][1].replace('Q', 'T')}"]
    if fut[N_REUNIOES - 1] in focus:
        resumo.append(f"Focus para a {fut[N_REUNIOES - 1]}: {_br(focus[fut[N_REUNIOES - 1]])}%")
    if modo == "condicionado":
        resumo.append(f"Condicionado à expectativa de inflação e à atividade da projeção da casa ({casa_nome}).")
    d = R["dados"]
    informacao = fdados.informacao({"meta": d["meta"], "ipca12": d["ipca12"], "ibc": d["ibc"], "focus12": d["focus12"],
                                    "meta_inf": d["meta_inf"]})
    fontes = {k: str(v) for k, v in d["fontes"].items()}
    chave = {"reuniao": ult["reuniao"], "semana": R["semana"], "casa": casa_nome}
    ident = f"{R['semana']}"
    return fs.edicao(
        ficha, ident, modo, chave, resumo, [tab_prox, tab_traj, tab_tri, tab_coef], [g], avaliacao,
        ponte.sugestoes(R["trimestres"], R["medias"], ult["reuniao"], modo), informacao, fontes, [],
        {"ultima_reuniao": ult["reuniao"], "meta": R["meta0"], "prob_proxima": {str(k): round(v, 4) for k, v in prox},
         "mediana": [float(v) for v in mediana], "media": [round(float(v), 3) for v in media], "faixa90": [[round(float(a), 3), round(float(b), 3)] for a, b in zip(lo, hi)],
         "datas": [f"{x:%Y-%m-%d}" for x in datas], "reunioes": fut[:N_REUNIOES], "regressores_hoje": {k: round(float(v), 3) for k, v in R["x0"].items()},
         "metricas_trajetoria": mt, "metricas_1": m1},
        casa=casa_nome, origem=f"meta até {ult['reuniao']}; Focus de {R['hoje']:%d/%m/%Y}")


def calcular(dados, modo="independente", casa=None, sims=4000):
    """Estima, avalia e projeta.

    Parameters
    ----------
    dados : dict
        Saída de `copom_modelo.coleta`.
    modo : str, default "independente"
        Modo da edição.
    casa : dict, optional
        Resultado congelado (modo condicionado).
    sims : int, default 4000
        Trajetórias simuladas.

    Returns
    -------
    dict
        Amostra, modelo, métricas, simulação, datas, médias trimestrais e
        metadados usados por `editar`.
    """
    warnings.filterwarnings("ignore")
    am, fut = cm.base(dados)
    modelo = cm.Probit(am)
    m1 = cm.metricas_oos(cm.avaliar(am))
    mt = cm.metricas_trajetoria(cm.avaliar_trajetoria(am, dados))
    ult = am.iloc[-1]
    hoje = dados["focus_selic"]["Data"].max()
    semana = (hoje - pd.Timedelta(days=(hoje.weekday() - 4) % 7)).strftime("%Y-%m-%d")
    x0 = cm.regressores(dados, [hoje], [ult["delta"]]).iloc[0][cm.REGRESSORES].to_dict()
    meta0 = float(dados["meta"].sort_index().iloc[-1])
    f12 = meta0 - x0["juro_real"]
    datas = cm.datas_futuras(ult["data"], N_REUNIOES)
    cenario = None
    if modo == "condicionado":
        cenario, f12 = cenario_da_casa(casa, datas, dados["meta_inf"])
    sim = cm.simular(modelo, x0, meta0, f12, n=N_REUNIOES, sims=sims, cenario=cenario)
    q0 = pd.Period(hoje, freq="Q")
    trimestres = [str(q0 + k) for k in range(N_TRIMESTRES)]
    medias = cm.media_trimestral(datas, sim["metas"], dados["meta"], trimestres)
    fsel = dados["focus_selic"]
    ultf = fsel[fsel["Data"] == hoje]
    focus = {r: float(v) for r, v in zip(ultf["Reuniao"], ultf["Mediana"])}
    return {"amostra": am, "futuras": fut, "modelo": modelo, "metricas_1": m1, "metricas_traj": mt, "hoje": hoje, "semana": semana,
            "x0": x0, "meta0": meta0, "datas": datas, "sim": sim, "trimestres": trimestres, "medias": medias,
            "focus_futuras": focus, "dados": dados}


def main(argv=None):
    """Roda o satélite Copom e grava a edição.

    Parameters
    ----------
    argv : list of str, optional
        Opções da linha de comando (`fpas.satelite.argumentos` mais
        ``--cache``, arquivo para guardar ou reaproveitar a coleta).

    Returns
    -------
    int
        Código de saída.
    """
    ficha = fs.ler_ficha(PASTA_SAT)
    ap = fs.argumentos(ficha["nome"], ficha)
    ap.add_argument("--cache", default="")
    a = ap.parse_args(argv)
    if a.cache and Path(a.cache).exists():
        dados = pickle.loads(Path(a.cache).read_bytes())
    else:
        dados = cm.coleta()
        if a.cache:
            Path(a.cache).parent.mkdir(parents=True, exist_ok=True)
            Path(a.cache).write_bytes(pickle.dumps(dados))
    casa = casa_nome = None
    if a.modo == "condicionado":
        casa, casa_nome = fs.casa_vigente(a.casa)
    R = calcular(dados, a.modo, casa)
    fs.gravar(PASTA_SAT, editar(R, ficha, a.modo, casa_nome), a.forcar, a.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

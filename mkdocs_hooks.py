"""Hooks do MkDocs: tabelas da documentação geradas do próprio código.

Marcadores numa página (``<!-- gerado:calibracao -->`` etc.) são trocados,
na hora do build, por tabelas montadas a partir de `qpm.modelo` e
`qpm.dados`. Assim a calibração, as equações e as variáveis da documentação
nunca divergem do código. As descrições ficam aqui; um teste
(``tests/test_documentacao.py``) falha se um parâmetro ou choque novo ficar
sem descrição.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def _caminho():
    """Garante a raiz do repositório no ``sys.path`` (o MkDocs restaura o
    caminho depois de carregar os hooks)."""
    if str(RAIZ) not in sys.path:
        sys.path.insert(0, str(RAIZ))

DESCRICAO_PARAMETROS = {
    # bloco, descrição
    "b1": ("Curva IS", "persistência do hiato"),
    "b2": ("Curva IS", "sensibilidade do hiato às condições monetárias"),
    "b3": ("Curva IS", "efeito do hiato dos EUA"),
    "b4": ("Curva IS", "peso do juro real nas condições monetárias (1 = câmbio real fora da IS)"),
    "a1": ("Phillips do núcleo", "peso da inflação passada de 12 meses (resto: expectativa)"),
    "a2": ("Phillips do núcleo", "sensibilidade aos custos marginais reais"),
    "a3": ("Phillips do núcleo", "peso do hiato nos custos marginais (resto: hiato do câmbio real)"),
    "a4": ("Phillips do núcleo", "repasse do choque de oferta passado ao núcleo"),
    "w_x": ("Inflação cheia", "peso do núcleo (industriais + serviços) no IPCA"),
    "rho_n": ("Inflação cheia", "persistência do desvio do não-núcleo em relação ao núcleo"),
    "a_oil": ("Petróleo", "repasse da variação real do Brent em reais (anualizada) ao não-núcleo; calibrado pelos repasses de gasolina, diesel e GLP desde mai/2023 e os pesos no IPCA (ADR 0056)"),
    "rho_oil": ("Petróleo", "persistência da variação real do Brent, AR(1) trimestral desde 2004"),
    "g1": ("Regra de Taylor", "suavização da Selic"),
    "g2": ("Regra de Taylor", "resposta ao núcleo esperado 3 trimestres à frente contra a meta efetiva do BC"),
    "k_meta": ("Regra de Taylor", "peso da meta do CMN na meta efetiva do BC (resto: meta percebida); ADR 0045"),
    "g3": ("Regra de Taylor", "resposta ao hiato"),
    "e1": ("Câmbio (UIP)", "peso do componente adaptativo na expectativa cambial"),
    "rho_g": ("Tendências", "persistência da produtividade de tendência"),
    "g_ss": ("Tendências", "crescimento potencial de longo prazo (% a.a. contínua)"),
    "rho_tar": ("Tendências", "persistência da meta percebida em torno da meta do CMN (meia-vida de cerca de 35 anos)"),
    "rho_prem": ("Tendências", "persistência do prêmio de risco"),
    "prem_ss": ("Tendências", "prêmio de risco de longo prazo (p.p.)"),
    "rho_dz": ("Tendências", "persistência da tendência do câmbio real"),
    "dz_ss": ("Tendências", "tendência do câmbio real de longo prazo (% a.a.)"),
    "alfa": ("Função de produção", "participação do capital no produto"),
    "lam_u": ("Função de produção", "emprego por p.p. de desemprego neutro, %: 1/(1 − u) com u = 8%"),
    "rho_k": ("Função de produção", "persistência do crescimento do capital"),
    "c_k": ("Função de produção", "resposta do capital ao hiato do trimestre anterior, p.p. a.a. por 1% de hiato"),
    "rho_ft": ("Função de produção", "persistência do crescimento da força de trabalho de tendência"),
    "gft_ss": ("Função de produção", "crescimento de longo prazo da força de trabalho (% a.a. contínua)"),
    "rho_ftg": ("Função de produção", "persistência do desvio da força de trabalho"),
    "tau1": ("Desemprego e capacidade", "persistência do hiato do desemprego"),
    "tau2": ("Desemprego e capacidade", "lei de Okun: hiato do desemprego por 1% de hiato do produto"),
    "kappa": ("Desemprego e capacidade", "utilização da capacidade por 1% de hiato do produto"),
    "rho_nuci": ("Desemprego e capacidade", "persistência da utilização de equilíbrio"),
    "nuci_ss": ("Desemprego e capacidade", "utilização da capacidade de longo prazo (%)"),
    "rho_yrw": ("EUA", "persistência do hiato"),
    "rho_pirw": ("EUA", "persistência do CPI"),
    "pirw_ss": ("EUA", "CPI de longo prazo (% a.a.)"),
    "rho_rsrw": ("EUA", "suavização do fed funds"),
    "rho_rrrw": ("EUA", "persistência do juro neutro"),
    "rrrw_ss": ("EUA", "juro neutro de longo prazo (% a.a.)"),
    "b6": ("Curva IS", "peso do hiato do spread de crédito nas condições monetárias"),
    "rho_spr": ("Crédito", "persistência do hiato do spread de crédito"),
    "c_spr": ("Crédito", "resposta do hiato do spread ao hiato do juro real (p.p. por p.p.)"),
    "b5": ("Curva IS", "peso do impulso fiscal (variação do primário estrutural em 4 trimestres) no hiato"),
    "c_cred": ("Expectativas", "quanto a inflação acima da meta desloca a meta percebida (credibilidade endógena)"),
    "rho_e12": ("Expectativas", "persistência da cunha entre o Focus 12 meses e a expectativa do modelo (ADR 0044)"),
    "rho_prim": ("Fiscal", "persistência do primário estrutural"),
    "f_div": ("Fiscal", "reação do primário estrutural à dívida acima da de longo prazo (p.p. do PIB por p.p.)"),
    "f_cic": ("Fiscal", "componente cíclico do primário (p.p. do PIB por 1% de hiato); zerado na 1.10.0"),
    "div_ss": ("Fiscal", "DBGG de longo prazo (% do PIB)"),
    "f_prem": ("Fiscal", "prêmio de risco por p.p. de dívida acima da de longo prazo"),
    "f_prim": ("Fiscal", "prêmio de risco por p.p. de primário abaixo do que estabiliza a dívida"),
    "prim_ss": ("Fiscal", "primário que estabiliza a dívida no longo prazo (% do PIB), derivado de div_ss e de r − g"),
}

DESCRICAO_CHOQUES = {
    "SHK_L_GDP_GAP": "demanda (hiato), p.p.",
    "SHK_L_GDP_BAR": "nível do PIB potencial, %",
    "SHK_DLA_GDP_BAR": "produtividade de tendência (crescimento potencial), p.p. a.a.",
    "SHK_DLA_CPIX": "núcleo (industriais + serviços), p.p. a.a.",
    "SHK_DLA_CPIN": "oferta: alimentação no domicílio + administrados, p.p. a.a.",
    "SHK_DLA_POIL": "petróleo: variação real anualizada do Brent, p.p. (tune do Brent em US$/barril)",
    "SHK_D4L_CPI_TAR": "meta percebida, p.p.",
    "SHK_D4L_CPI_META": "mudança da meta do CMN, p.p. (calibrado, fora da estimação)",
    "SHK_RS": "política monetária, p.p. a.a.",
    "SHK_PREM": "prêmio de risco, p.p.",
    "SHK_DLA_Z_BAR": "tendência do câmbio real, p.p. a.a.",
    "SHK_L_Z_BAR": "câmbio real de equilíbrio, %",
    "SHK_L_Z": "câmbio real (UIP), %",
    "SHK_UNR_GAP": "hiato do desemprego, p.p.",
    "SHK_UNR_BAR": "desemprego neutro, p.p.",
    "SHK_NUCI": "utilização da capacidade, p.p.",
    "SHK_NUCI_BAR": "utilização de equilíbrio, p.p.",
    "SHK_DLA_CAP": "crescimento do capital, p.p. a.a.",
    "SHK_DLA_FT_BAR": "força de trabalho de tendência, p.p. a.a.",
    "SHK_L_FT_GAP": "desvio da força de trabalho, %",
    "SHK_L_GDP_RW_GAP": "demanda dos EUA, p.p.",
    "SHK_DLA_CPI_RW": "inflação dos EUA, p.p. a.a.",
    "SHK_RS_RW": "fed funds, p.p. a.a.",
    "SHK_RR_RW_BAR": "juro neutro dos EUA, p.p.",
    "SHK_SPR_GAP": "hiato do spread de crédito, p.p.",
    "SHK_SPR_BAR": "tendência do spread de crédito, p.p.",
    "SHK_PRIM": "primário estrutural, p.p. do PIB",
    "SHK_DIV": "ajustes patrimoniais da dívida (câmbio, reservas, bancos públicos), p.p. do PIB",
    "SHK_E12": "inovação da cunha entre o Focus 12 meses e a expectativa do modelo, p.p. (a cunha é persistente desde a 1.16.0)",
}


def _num(v):
    t = f"{v:.4f}".rstrip("0").rstrip(".")
    return t.replace(".", ",")


def tabela_calibracao():
    _caminho()
    from qpm import modelo as M
    linhas = ["| Bloco | Parâmetro | Descrição | Valor |", "|---|---|---|---|"]
    for k, v in M.PARAMETROS.items():
        bloco, desc = DESCRICAO_PARAMETROS.get(k, ("?", "sem descrição"))
        linhas.append(f"| {bloco} | `{k}` | {desc} | {_num(v)} |")
    return "\n".join(linhas)


def tabela_choques():
    _caminho()
    from qpm import modelo as M
    tun = {}
    for v, d in M.TUNAVEIS.items():
        tun.setdefault(d["choque"], []).append(f"`{v}`")
    linhas = ["| Choque | O que move (unidade) | Desvio-padrão | Absorve tunes de |", "|---|---|---|---|"]
    for k, v in M.CHOQUES.items():
        linhas.append(f"| `{k}` | {DESCRICAO_CHOQUES.get(k, 'sem descrição')} | {_num(v)} | {', '.join(tun.get(k, [])) or '–'} |")
    return "\n".join(linhas)


def tabela_equacoes():
    _caminho()
    from qpm import modelo as M
    return "```text\n" + "\n".join(M.EQUACOES) + "\n```"


def tabela_tunaveis():
    _caminho()
    from qpm import modelo as M
    linhas = ["| Variável | Rótulo na interface | Choque usado |", "|---|---|---|"]
    for v, d in M.TUNAVEIS.items():
        linhas.append(f"| `{v}` | {d['rotulo']} | `{d['choque']}` |")
    return "\n".join(linhas)


def tabela_observaveis():
    _caminho()
    from qpm import modelo as M
    return ", ".join(f"`{v}`" for v in M.OBSERVAVEIS)


def tabela_series():
    _caminho()
    from qpm import dados as D
    linhas = ["| Nome no pipeline | Fonte | Código |", "|---|---|---|"]
    for k, c in D.SGS.items():
        linhas.append(f"| `{k}` | BCB SGS | {c} |")
    for k, c in D.FRED.items():
        linhas.append(f"| `{k}` | FRED | {c} |")
    linhas.append("| `ipca_sa` | IBGE SIDRA | tabela 118 |")
    linhas.append("| `desemp_pnad` (primária) | IBGE SIDRA | tabela 6381 |")
    linhas.append("| `focus_anual` | BCB Focus (Olinda) | IPCA anual |")
    return "\n".join(linhas)


def tabela_grupos_choques():
    _caminho()
    from qpm import modelo as M
    linhas = ["| Grupo | Choques |", "|---|---|"]
    for g, cs in M.GRUPOS_CHOQUES.items():
        linhas.append(f"| {g} | {', '.join(f'`{c}`' for c in cs)} |")
    return "\n".join(linhas)


GERADORES = {
    "calibracao": tabela_calibracao,
    "choques": tabela_choques,
    "equacoes": tabela_equacoes,
    "tunaveis": tabela_tunaveis,
    "observaveis": tabela_observaveis,
    "series": tabela_series,
    "grupos_choques": tabela_grupos_choques,
}
_MARCA = re.compile(r"<!--\s*gerado:(\w+)\s*-->")


def on_page_markdown(markdown, page, config, files):
    """Troca os marcadores ``<!-- gerado:nome -->`` pelas tabelas do código."""
    def troca(m):
        nome = m.group(1)
        if nome not in GERADORES:
            raise KeyError(f"{page.file.src_path}: marcador desconhecido gerado:{nome}")
        return GERADORES[nome]()
    return _MARCA.sub(troca, markdown)

"""Congelamento, relatório da rodada e publicação do painel, do arquivo de
tunes ao ``site/data`` (sem rede, numa cópia mínima do repositório)."""
import json
import shutil
from pathlib import Path

import pytest

from qpm import chave_vintage, congelar, publicar, relatorio

RAIZ = Path(__file__).resolve().parent.parent
FOCUS = {"data": "2026-12-18", "valores": {str(a): {"ipca": 4.0, "pib": 2.0, "selic": 12.0, "cambio": 5.5} for a in range(2026, 2030)}}


@pytest.fixture
def raiz(tmp_path, monkeypatch):
    """Repositório mínimo: a última vintage, um satélite e uma rodada com um tune."""
    v = max((p.name for p in (RAIZ / "vintages").iterdir() if (p / "estado.json").exists()), key=chave_vintage)
    shutil.copytree(RAIZ / "vintages" / v, tmp_path / "vintages" / v)
    shutil.copytree(RAIZ / "satelites" / "curva" / "saida", tmp_path / "satelites" / "curva" / "saida")
    shutil.copy(RAIZ / "satelites" / "curva" / "ficha.toml", tmp_path / "satelites" / "curva" / "ficha.toml")
    est = json.loads((tmp_path / "vintages" / v / "estado.json").read_text())
    (tmp_path / "rodadas").mkdir()
    (tmp_path / "rodadas" / "teste.json").write_text(json.dumps({
        "rodada": "2099-01", "base_vintage": v, "autor": "Teste", "nota": "Nota da rodada.",
        "tunes": [{"var": "RS", "trimestre": est["trimestres_proj"][1], "valor": 13.0, "motivo": "comunicado do Copom"}]}))
    for m in (congelar, relatorio, publicar):
        monkeypatch.setattr(m, "RAIZ", tmp_path)
    monkeypatch.setattr(relatorio, "focus_anual", lambda anos: FOCUS)
    return tmp_path


def test_resultado_congelado_nao_e_refeito(raiz, capsys):
    arq, res = raiz / "rodadas" / "teste.json", raiz / "rodadas" / "teste.resultado.json"
    assert congelar.main([str(arq)]) == 0
    antes = res.read_bytes()
    assert json.loads(antes)["projecao"]["RS"][1] == pytest.approx(13.0, abs=1e-3)
    assert congelar.main([str(arq)]) == 1 and "não é refeito" in capsys.readouterr().err
    assert congelar.main([str(arq), "--saida", str(raiz / "outra")]) == 0
    assert res.read_bytes() == antes and (raiz / "outra" / "teste.resultado.json").exists()


def test_relatorio_da_rodada(raiz):
    congelar.main([str(raiz / "rodadas" / "teste.json")])
    res = raiz / "rodadas" / "teste.resultado.json"
    antes = res.read_bytes()
    relatorio.gerar(res)
    md = (raiz / "rodadas" / "teste.relatorio.md").read_text()
    for texto in ("2099-01", "Teste", "Nota da rodada.", "comunicado do Copom", "13,0", "Focus"):
        assert texto in md, texto
    assert "nan" not in md.lower().split() and "None" not in md
    html = (raiz / "rodadas" / "teste.relatorio.html").read_text()
    assert "<table>" in html and "Nota da rodada." in html
    assert json.loads((raiz / "rodadas" / "teste.focus.json").read_text()) == FOCUS
    assert res.read_bytes() == antes


def test_relatorio_sem_focus(raiz, monkeypatch):
    def fora(anos):
        raise RuntimeError("Focus fora do ar")
    monkeypatch.setattr(relatorio, "focus_anual", fora)
    congelar.main([str(raiz / "rodadas" / "teste.json")])
    relatorio.gerar(raiz / "rodadas" / "teste.resultado.json")
    assert (raiz / "rodadas" / "teste.relatorio.html").exists() and not (raiz / "rodadas" / "teste.focus.json").exists()


def test_publicar_monta_o_painel(raiz):
    congelar.main([str(raiz / "rodadas" / "teste.json")])
    relatorio.gerar(raiz / "rodadas" / "teste.resultado.json")
    ruim = raiz / "satelites" / "ruim"
    ruim.mkdir()
    (ruim / "ficha.toml").write_text("chave = ")           # ficha inválida não derruba a publicação
    velho = raiz / "site" / "data" / "sobra.json"
    velho.parent.mkdir(parents=True)
    velho.write_text("{}")
    publicar.main()
    d = raiz / "site" / "data"
    ind = json.loads((d / "indice.json").read_text())
    assert not velho.exists()
    assert ind["casa"] == "teste.resultado.json" and (d / "vintages" / f"{ind['ultima_vintage']}.json").exists()
    r = ind["rodadas"][0]
    assert r["n_tunes"] == 1 and (d / "rodadas" / r["relatorio"]).exists() and (d / "rodadas" / r["focus"]).exists()
    assert [s["chave"] for s in ind["satelites"]] == ["curva"]
    assert (d / "satelites" / "curva" / "independente" / "ultima.json").exists()
    assert json.loads((d / "avaliacoes" / "teste.json").read_text())["status"] == "aguardando"


def test_mudou_a_base():
    l = {"ano": 2027, "pib": 1.5, "ipca": 4.5, "selic_4t": 13.0, "cambio_4t": 5.5}
    est = lambda **k: {"trimestres_proj": ["2026Q4"], "anual_base": [dict(l, **k)]}
    assert publicar.mudou_a_base(est(), None) is None and publicar.mudou_a_base(est(pib=1.55), est()) == []
    assert publicar.mudou_a_base(est(ipca=4.7, selic_4t=13.5, pib=1.6), est()) == [
        {"ano": 2027, "chave": "selic_4t", "de": 13.0, "para": 13.5}, {"ano": 2027, "chave": "ipca", "de": 4.5, "para": 4.7}]

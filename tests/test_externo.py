"""Hiato dos EUA no satélite de premissas externas (ADR 0083). Roda sem rede."""
import pandas as pd
import pytest

from satelites.externo.rodar import fechar_hiato

Q = lambda t: pd.Period(t, freq="Q")  # noqa: E731


@pytest.mark.parametrize("valor", [2.016, -1.5])
def test_fecha_em_linha_reta_e_fica_em_zero(valor):
    h = fechar_hiato(valor, Q("2026Q4"), Q("2030Q1"), Q("2030Q3"))
    v = list(h.values())
    assert v[0] == pytest.approx(valor) and h[Q("2030Q1")] == pytest.approx(0)
    assert h[Q("2030Q3")] == 0
    passos = [b - a for a, b in zip(v[:13], v[1:14])]
    assert passos == pytest.approx([-valor / 13] * 13)


def test_trajetoria_parte_do_ultimo_hiato(monkeypatch):
    """Com PIB e potencial conhecidos, o hiato começa no FOMC e termina em zero."""
    from satelites.externo import rodar
    tri = pd.date_range("2010-01-01", "2026-07-01", freq="QS")
    mes = pd.date_range("2010-01-01", "2026-11-01", freq="MS")
    pot = pd.Series(100 * 1.02 ** (pd.RangeIndex(120) / 4), index=pd.date_range("2010-01-01", periods=120, freq="QS"))
    indice = pd.Series(100 * 1.02 ** (pd.RangeIndex(len(mes)) / 12), index=mes)
    anos = pd.to_datetime(["2026-01-01", "2027-01-01", "2028-01-01", "2029-01-01"])
    lp = pd.Series([2.0], index=pd.to_datetime(["2026-12-09"]))
    series = {"GDPC1": pot[tri] * 1.02, "GDPPOT": pot, "CPIAUCSL": indice, "PCEPI": indice,
              "FEDFUNDS": pd.Series(3.5, index=mes), "FEDTARMD": pd.Series(3.5, index=anos),
              "PCECTPIMD": pd.Series(2.0, index=anos), "GDPC1MD": pd.Series(2.5, index=anos),
              "FEDTARMDLR": lp, "PCECTPIMDLR": lp, "GDPC1MDLR": lp}
    monkeypatch.setattr(rodar, "serie", lambda c: (series[c], "teste"))
    linhas, meta, _ = rodar.trajetorias()
    h = {l["trimestre"]: l["L_GDP_RW_GAP"] for l in linhas}
    assert meta["hiato_fecha"] == "2030Q1" and h["2030Q1"] == 0
    assert h["2026Q4"] > h["2027Q1"] > h["2029Q4"] > 0

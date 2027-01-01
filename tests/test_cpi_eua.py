"""CPI dos EUA de mês sem divulgação (ADR 0082). Roda sem rede."""
import numpy as np
import pandas as pd
import pytest

from fpas.dados import ler_cache, preencher_cpi_eua


def _serie(valores, inicio="2025-07-01"):
    return pd.Series(valores, index=pd.date_range(inicio, periods=len(valores), freq="MS"), dtype=float)


def test_mes_isolado_recebe_a_media_dos_dois_anteriores():
    s = _serie([100, 102, 104, np.nan, 110])
    novo = preencher_cpi_eua(s.dropna())
    assert novo["2025-10-01"] == pytest.approx(103)
    pd.testing.assert_series_equal(novo.drop(pd.Timestamp("2025-10-01")), s.dropna(), check_freq=False)
    assert s.isna().sum() == 1  # não altera a entrada


def test_nao_preenche_falha_longa_nem_o_fim():
    assert len(preencher_cpi_eua(_serie([100, 102, np.nan, np.nan, 110, 111]))) == 4
    assert preencher_cpi_eua(_serie([100, 102, np.nan])).index[-1] == pd.Timestamp("2025-08-01")
    assert len(preencher_cpi_eua(_serie([100, np.nan, 102, 103]))) == 3  # só um mês antes
    assert preencher_cpi_eua(pd.Series(dtype=float)).empty


def test_outubro_de_2025():
    s = ler_cache("fred_CPIAUCSL")
    if s is None or pd.Timestamp("2025-10-01") in s.index:
        pytest.skip("cópia local ausente, ou o dado foi divulgado")
    assert preencher_cpi_eua(s)["2025-10-01"] == pytest.approx((s["2025-08-01"] + s["2025-09-01"]) / 2)


@pytest.fixture(scope="module")
def bruto():
    """Dados da cópia local, sem rede e sem gravar."""
    import fpas.dados as FD
    from qpm import dados

    def falha(*a, **k):
        raise OSError("sem rede nos testes")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(FD, "_get", falha)
        mp.setattr(dados, "_get", falha)
        mp.setattr(dados, "_salvar_cache", lambda *a, **k: None)
        for n in ("serie_sgs", "tabela_sidra", "fred"):
            mp.setattr(dados, n, falha)
        try:
            return dados.baixar()[0]
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"cópia local incompleta: {e}")


def test_variacao_nao_atravessa_trimestre_sem_dado(bruto):
    from qpm import dados
    cpi = bruto["us_cpi"]
    um = dados.montar({**bruto, "us_cpi": cpi.drop(pd.Timestamp("2024-05-01"))})
    assert um.loc["2024Q2":"2024Q3", ["DLA_CPI_RW", "L_Z"]].notna().all().all()
    dois = dados.montar({**bruto, "us_cpi": cpi.drop(pd.to_datetime(["2024-05-01", "2024-06-01"]))})
    assert dois.loc["2024Q2":"2024Q3", "DLA_CPI_RW"].isna().all()
    assert np.isfinite(dois.loc["2024Q4", "DLA_CPI_RW"])

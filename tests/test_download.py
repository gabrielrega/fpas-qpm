"""O download tem limite de tempo total e acusa resposta incompleta (sem rede externa)."""
import http.server
import threading
import time
import urllib.error

import pytest

from fpas import dados


class _Servidor(http.server.BaseHTTPRequestHandler):
    pedidos = []

    def do_GET(self):  # noqa: N802
        self.pedidos.append(self.path)
        if self.path == "/recusa":
            self.send_error(403)
            return
        self.send_response(200)
        self.send_header("Content-Length", "200000" if self.path != "/ok" else "150000")
        self.end_headers()
        try:
            if self.path == "/ok":
                self.wfile.write(b"x" * 150000)
            elif self.path == "/curto":
                self.wfile.write(b"x" * 10)
            else:
                for _ in range(100):
                    self.wfile.write(b"x")
                    self.wfile.flush()
                    time.sleep(0.05)
        except OSError:
            pass

    def log_message(self, *a):
        pass


@pytest.fixture
def url(monkeypatch):
    monkeypatch.setenv("no_proxy", "*")
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Servidor)
    dados._FORA.clear()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()
    dados._FORA.clear()


def test_download_inteiro(url):
    assert len(dados.baixar(url + "/ok", tentativas=1, timeout=5)) == 150000


def test_servidor_lento_nao_prende(url):
    t = time.monotonic()
    with pytest.raises(RuntimeError, match="passou de"):
        dados.baixar(url + "/lento", tentativas=1, timeout=0.3)
    assert time.monotonic() - t < 4.5


def test_resposta_incompleta(url):
    with pytest.raises(RuntimeError, match="incompleto"):
        dados.baixar(url + "/curto", tentativas=1, timeout=5)


def test_recusa_nao_e_repetida(url):
    _Servidor.pedidos.clear()
    with pytest.raises(RuntimeError, match="403"):
        dados.baixar(url + "/recusa", tentativas=4, timeout=5)
    assert _Servidor.pedidos == ["/recusa"]


def test_falha_da_anp_vale_para_os_dois_produtos(monkeypatch):
    from satelites.combustiveis import combustiveis_modelo as cm
    n = []

    def falha(url, **k):
        n.append(url)
        raise RuntimeError("sem rota")
    monkeypatch.setattr(cm.fdados, "baixar", falha)
    d = cm.coleta_anp()
    assert len(n) == 2 and all("cópia local" in f for f in d["fontes"].values())


def test_site_fora_ganha_uma_tentativa_curta(monkeypatch):
    n = []

    def sem_rota(req, timeout):
        n.append(timeout)
        raise OSError("Network is unreachable")
    monkeypatch.setattr(dados.urllib.request, "urlopen", sem_rota)
    monkeypatch.setattr(dados.time, "sleep", lambda s: None)
    monkeypatch.setattr(dados, "_FORA", set())
    for k in range(3):
        with pytest.raises(RuntimeError):
            dados.baixar(f"https://fora.exemplo/{k}", tentativas=3, timeout=60)
    assert n == [60, 60, 60, dados.ESPERA_FORA, dados.ESPERA_FORA]


@pytest.mark.parametrize("codigo, pedidos", [(404, 4), (None, 1)])
def test_arrecadacao_so_volta_um_mes_se_o_arquivo_nao_existe(monkeypatch, codigo, pedidos):
    from blocos import contas_fiscais as cf
    n = []

    def baixar(url, **k):
        n.append(url)
        raise RuntimeError("falha") from (urllib.error.HTTPError(url, codigo, "", None, None) if codigo else OSError("sem rota"))
    monkeypatch.setattr(cf.fdados, "baixar", baixar)
    with pytest.raises(RuntimeError):
        cf._baixar_receita("Tabela IV", "2026-12-23")
    assert len(n) == pedidos


def test_copia_do_sgs_guarda_o_inicio_mais_antigo(tmp_path, monkeypatch):
    import pandas as pd
    monkeypatch.setattr(dados, "CACHE", tmp_path)
    s = pd.Series(range(36), index=pd.date_range("2001-01-01", periods=36, freq="MS"), dtype=float)
    monkeypatch.setattr(dados, "sgs", lambda c, i: s.loc[pd.to_datetime(i, dayfirst=True):])
    dados.serie_sgs(1, "01/01/2001")
    x, _ = dados.serie_sgs(1, "01/01/2002")
    assert len(x) == 24 and len(dados.ler_cache("sgs_1")) == 36

    def falha(c, i):
        raise RuntimeError("fora")
    monkeypatch.setattr(dados, "sgs", falha)
    y, f = dados.serie_sgs(1, "01/01/2002")
    assert y.tolist() == x.tolist() and "cópia local" in f


def test_focus_tenta_de_novo_se_a_resposta_nao_e_json(monkeypatch):
    r = [b"<html>erro</html>", b'{"value": [{"Mediana": 4.0}]}']
    monkeypatch.setattr(dados, "_get", lambda *a, **k: r.pop(0))
    monkeypatch.setattr(dados.time, "sleep", lambda s: None)
    assert dados.olinda("X", "1 eq 1", "Mediana", "Data")["Mediana"].tolist() == [4.0]

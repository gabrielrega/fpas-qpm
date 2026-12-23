"""O download tem limite de tempo total e acusa resposta incompleta (sem rede externa)."""
import http.server
import threading
import time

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
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()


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

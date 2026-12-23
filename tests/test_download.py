"""O download tem limite de tempo total e acusa resposta incompleta (sem rede externa)."""
import http.server
import threading
import time

import pytest

from fpas import dados


class _Servidor(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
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

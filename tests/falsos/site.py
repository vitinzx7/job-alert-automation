"""Servidor local que faz o papel de um site nos testes."""

from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Self


class SiteFalso:
    def __init__(self) -> None:
        site = self

        class Atendente(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                with suppress(ConnectionError):  # Quem pediu desistiu de esperar.
                    site._atende(self)

            do_POST = do_GET
            do_PUT = do_GET

            def log_message(self, *_: Any) -> None:
                pass

        self._servidor = ThreadingHTTPServer(("127.0.0.1", 0), Atendente)
        self.endereco = f"http://127.0.0.1:{self._servidor.server_port}"

    def __enter__(self) -> Self:
        Thread(target=self._servidor.serve_forever, args=(0.01,), daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self._servidor.shutdown()
        self._servidor.server_close()

    def _atende(self, conexao: BaseHTTPRequestHandler) -> None:
        raise NotImplementedError

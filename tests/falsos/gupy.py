"""Gupy de mentira, para os testes não acessarem o site.

Repete o que a Gupy fez quando foi conferida, em 23/12/2026: filtra por estado e por tipo de
vaga, ignora parâmetro desconhecido e manda as mais novas primeiro.
"""

import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Self
from urllib.parse import parse_qsl, urlsplit

from job_alert.texto import simplifica


def vaga_da_gupy(numero: int, **mudancas: Any) -> dict[str, Any]:
    ontem = datetime.now(UTC) - timedelta(days=1)
    vaga = {
        "id": numero,
        "name": "Estágio em Suporte de TI",
        "careerPageName": "Empresa Exemplo",
        "city": "Campinas",
        "state": "São Paulo",
        "workplaceType": "on-site",
        "publishedDate": ontem.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "description": "Atender chamados e cuidar dos computadores.",
        "jobUrl": f"https://exemplo.gupy.io/job/{numero}?jobBoardSource=gupy_portal",
    }
    return vaga | mudancas


@dataclass(frozen=True)
class Pedido:
    parametros: dict[str, str]
    agente: str
    hora: float


@dataclass(frozen=True)
class Defeito:
    codigo: int = 200
    demora: float = 0
    corpo: bytes | None = None
    conta_gotas: float = 0
    """Pausa depois de cada byte."""


class GupyFalsa:
    def __init__(self) -> None:
        self.vagas: list[dict[str, Any]] = []
        self.pedidos: list[Pedido] = []
        self.defeitos: dict[int, Defeito] = {}
        """Defeito de cada pedido, contando a partir do 1."""

        gupy = self

        class Atendente(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                gupy._atende(self)

            def log_message(self, *_: Any) -> None:
                pass

        self._servidor = ThreadingHTTPServer(("127.0.0.1", 0), Atendente)
        self.endereco = f"http://127.0.0.1:{self._servidor.server_port}/api/job-search/jobs"

    def __enter__(self) -> Self:
        Thread(target=self._servidor.serve_forever, args=(0.01,), daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self._servidor.shutdown()
        self._servidor.server_close()

    def _atende(self, conexao: BaseHTTPRequestHandler) -> None:
        parametros = dict(parse_qsl(urlsplit(conexao.path).query))
        self.pedidos.append(
            Pedido(parametros, conexao.headers.get("User-Agent", ""), time.monotonic())
        )
        defeito = self.defeitos.get(len(self.pedidos), Defeito())
        corpo = defeito.corpo
        if corpo is None:
            corpo = json.dumps(self._procura(parametros)).encode()

        time.sleep(defeito.demora)
        try:
            conexao.send_response(defeito.codigo)
            conexao.send_header("Content-Length", str(len(corpo)))
            conexao.end_headers()
            if not defeito.conta_gotas:
                conexao.wfile.write(corpo)
                return
            for byte in corpo:
                conexao.wfile.write(bytes([byte]))
                time.sleep(defeito.conta_gotas)
        except ConnectionError:
            pass  # Quem pediu desistiu de esperar.

    def _procura(self, parametros: dict[str, str]) -> dict[str, Any]:
        achadas = [
            vaga
            for vaga in self.vagas
            if simplifica(parametros.get("jobName", "")) in simplifica(vaga["name"])
            and all(
                vaga.get(campo) == parametros[campo]
                for campo in ("state", "workplaceType")
                if campo in parametros
            )
        ]
        achadas.sort(key=lambda vaga: str(vaga["publishedDate"]), reverse=True)
        limite = int(parametros.get("limit", 10))
        inicio = int(parametros.get("offset", 0))
        return {
            "data": achadas[inicio : inicio + limite],
            "pagination": {"offset": inicio, "limit": limite, "total": len(achadas)},
        }

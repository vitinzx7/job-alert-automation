"""Conversa com a API do GitHub usando o token que o Actions entrega a cada rodada."""

import json
import os
from dataclasses import dataclass, field
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

VARIAVEIS = ("GITHUB_API_URL", "GITHUB_REPOSITORY", "GITHUB_TOKEN")
CABECALHOS = {
    "Accept": "application/vnd.github+json",
    "Content-Type": "application/json",
    "User-Agent": "job-alert-automation",
    "X-GitHub-Api-Version": "2026-03-10",
}
ESPERA = 10  # Em segundos.


class ErroDoGitHub(Exception):
    pass


class NaoEncontrado(ErroDoGitHub):
    pass


class SemDesvio(HTTPRedirectHandler):
    """Recusa a resposta que manda para outro endereço, porque o urllib levaria o token junto."""

    def redirect_request(self, *_: Any, **__: Any) -> None:
        return None


abre = build_opener(SemDesvio).open


@dataclass(frozen=True)
class GitHub:
    endereco: str
    repositorio: str
    token: str = field(repr=False)

    @property
    def dono(self) -> str:
        return self.repositorio.split("/")[0]

    def pede(self, metodo: str, caminho: str, dados: dict[str, Any] | None = None) -> Any:
        pedido = Request(
            f"{self.endereco}/repos/{self.repositorio}/{caminho}",
            data=None if dados is None else json.dumps(dados).encode(),
            headers={**CABECALHOS, "Authorization": f"Bearer {self.token}"},
            method=metodo,
        )
        try:
            with abre(pedido, timeout=ESPERA) as resposta:
                return json.load(resposta)
        except HTTPError as erro:
            erro.close()
            tipo = NaoEncontrado if erro.code == 404 else ErroDoGitHub
            raise tipo(
                f"O GitHub respondeu com o erro {erro.code} ao pedido {metodo} {caminho}."
            ) from None
        except (OSError, HTTPException, ValueError):
            raise ErroDoGitHub(
                f"O GitHub não deu uma resposta válida ao pedido {metodo} {caminho}."
            ) from None


def conecta() -> GitHub:
    valores = {nome: os.environ.get(nome, "") for nome in VARIAVEIS}
    faltam = [nome for nome, valor in valores.items() if not valor]
    if faltam:
        raise ErroDoGitHub(f"Falta o que só o GitHub Actions entrega: {', '.join(faltam)}.")
    return GitHub(*valores.values())

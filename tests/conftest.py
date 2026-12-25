import socket
from collections.abc import Callable, Iterator
from typing import Any, NamedTuple

import pytest

from job_alert.__main__ import main
from job_alert.gupy import Ritmo
from tests.falsos.github import GitHubFalso
from tests.falsos.gupy import GupyFalsa

CONFIG = 'palavras = ["suporte"]\nestado = "SP"\nniveis = ["estagio"]'


class Rodada(NamedTuple):
    codigo: int
    saida: str
    erro: str


Roda = Callable[..., Rodada]


@pytest.fixture(autouse=True)
def sem_internet(monkeypatch: pytest.MonkeyPatch) -> None:
    """Derruba o teste que tentar sair do computador."""
    procura = socket.getaddrinfo

    def so_local(servidor: Any, *resto: Any, **opcoes: Any) -> Any:
        assert servidor == "127.0.0.1", f"O teste tentou acessar {servidor}"
        return procura(servidor, *resto, **opcoes)

    monkeypatch.setattr(socket, "getaddrinfo", so_local)


@pytest.fixture
def gupy() -> Iterator[GupyFalsa]:
    with GupyFalsa() as falsa:
        yield falsa


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> Iterator[GitHubFalso]:
    with GitHubFalso() as falso:
        monkeypatch.setenv("GITHUB_API_URL", falso.endereco)
        monkeypatch.setenv("GITHUB_REPOSITORY", falso.repositorio)
        monkeypatch.setenv("GITHUB_TOKEN", falso.token)
        yield falso


@pytest.fixture
def roda(
    gupy: GupyFalsa,
    github: GitHubFalso,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Roda:
    """Roda o programa inteiro com a Gupy e o GitHub falsos."""

    def uma_vez(config: str = CONFIG, evento: str = "schedule") -> Rodada:
        monkeypatch.setenv("CONFIG", config)
        monkeypatch.setenv("GITHUB_EVENT_NAME", evento)
        codigo = main(gupy.endereco, Ritmo(pausa=0))
        return Rodada(codigo, *capsys.readouterr())

    return uma_vez

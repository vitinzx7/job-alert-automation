import socket
from collections.abc import Iterator
from typing import Any

import pytest

from tests.falsos.github import GitHubFalso
from tests.falsos.gupy import GupyFalsa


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

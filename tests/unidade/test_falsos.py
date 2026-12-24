import json
from base64 import b64encode
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pytest

from tests.falsos.github import GitHubFalso, versao
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy


def numeros(gupy: GupyFalsa, **parametros: Any) -> list[int]:
    with urlopen(f"{gupy.endereco}?{urlencode(parametros)}", timeout=5) as resposta:
        return [vaga["id"] for vaga in json.load(resposta)["data"]]


def test_gupy_falsa_filtra_como_a_de_verdade(gupy: GupyFalsa) -> None:
    gupy.vagas = [
        vaga_da_gupy(1, publishedDate="2026-12-01T12:00:00.000Z"),
        vaga_da_gupy(2, publishedDate="2026-12-20T12:00:00.000Z"),
        vaga_da_gupy(3, state="", workplaceType="remote", publishedDate="2026-12-23"),
        vaga_da_gupy(4, name="Estágio em Direito", publishedDate="2026-12-22"),
    ]

    assert numeros(gupy, jobName="suporte", state="São Paulo") == [2, 1]
    assert numeros(gupy, jobName="suporte", workplaceType="remote") == [3]
    assert numeros(gupy, jobName="estagio", isRemoteWork="true", limit=2) == [3, 4]


def codigo_ao_gravar(github: GitHubFalso, **dados: str) -> int:
    pedido = Request(
        f"{github.endereco}/repos/{github.repositorio}/contents/lista.txt",
        data=json.dumps({"message": "teste", "branch": "main", **dados}).encode(),
        headers={"Authorization": f"Bearer {github.token}"},
        method="PUT",
    )
    try:
        with urlopen(pedido, timeout=5) as resposta:
            return int(resposta.status)
    except HTTPError as erro:
        erro.close()
        return erro.code


def test_github_falso_so_troca_o_arquivo_com_a_versao_atual(github: GitHubFalso) -> None:
    antigo, novo = b64encode(b"antigo").decode(), b64encode(b"novo").decode()

    assert codigo_ao_gravar(github, content=antigo) == 201
    assert codigo_ao_gravar(github, content=novo) == 422
    assert codigo_ao_gravar(github, content=novo, sha=versao(b"outro")) == 409
    assert github.branches["main"]["lista.txt"] == b"antigo"

    assert codigo_ao_gravar(github, content=novo, sha=versao(b"antigo")) == 200
    assert github.branches["main"]["lista.txt"] == b"novo"


def test_teste_nao_consegue_sair_do_computador() -> None:
    with pytest.raises(AssertionError, match=r"tentou acessar portal\.gupy\.io"):
        urlopen("http://portal.gupy.io", timeout=5)

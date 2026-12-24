import json
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

import pytest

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


def test_teste_nao_consegue_sair_do_computador() -> None:
    with pytest.raises(AssertionError, match=r"tentou acessar portal\.gupy\.io"):
        urlopen("http://portal.gupy.io", timeout=5)

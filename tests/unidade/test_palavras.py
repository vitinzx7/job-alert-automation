import pytest

from job_alert.palavras import NIVEIS, alguma_de
from job_alert.texto import simplifica


@pytest.mark.parametrize("lista", NIVEIS.values(), ids=NIVEIS)
def test_palavras_estao_sem_acento_e_em_minuscula(lista: tuple[str, ...]) -> None:
    assert [palavra for palavra in lista if simplifica(palavra) != palavra] == []


def test_espaco_vale_por_hifen_ou_por_nada() -> None:
    busca = alguma_de(["help desk"])

    assert all(busca.search(texto) for texto in ("help desk n1", "help-desk", "(helpdesk)"))
    assert not busca.search("help desks")

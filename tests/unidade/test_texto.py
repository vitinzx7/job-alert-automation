import pytest

from job_alert.texto import limpa, simplifica


def test_simplifica_tira_acento_maiuscula_e_espaco_sobrando() -> None:
    assert simplifica("  Estágio   JÚNIOR ") == "estagio junior"


@pytest.mark.parametrize(
    ("sujo", "limpo"),
    [
        ("Está\u200bgio em Re\u00addes", "Estágio em Redes"),
        ("\ufeffEstágio em TI\u202e", "Estágio em TI"),
        ("Estágio\x00 em\x1b TI\ud800", "Estágio em TI"),
        ("Esta\u0301gio em ＴＩ", "Estágio em TI"),
        ("Estágio\n\n em\xa0TI ", "Estágio em TI"),
        ("<b>Estágio</b> em TI<br/>", "Estágio em TI"),
        ('Estágio em TI <a href="https://golpe.example">clique</a>', "Estágio em TI clique"),
        ("Estágio em TI <!-- texto -->", "Estágio em TI"),
        ("＜b＞Estágio＜/b＞ em TI", "Estágio em TI"),
        ("<\u200bb>Estágio em TI", "Estágio em TI"),
    ],
    ids=[
        "invisivel-no-meio",
        "invisivel-na-ponta",
        "controle-e-par-solto",
        "acento-separado-e-letra-larga",
        "quebra-de-linha",
        "tag",
        "tag-com-link",
        "comentario",
        "tag-com-letra-larga",
        "tag-com-invisivel",
    ],
)
def test_limpa_tira_o_que_nao_aparece(sujo: str, limpo: str) -> None:
    assert limpa(sujo) == limpo


@pytest.mark.parametrize(
    "titulo", ["<ESTÁGIO EM TI>", "<<< Estágio em TI >>>", "Estágio | P&D | C# e C++", "TI <3"]
)
def test_limpa_nao_mexe_no_que_e_texto(titulo: str) -> None:
    assert limpa(titulo) == titulo

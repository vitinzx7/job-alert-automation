import pytest

from job_alert.texto import desarma, esconde_texto, limpa, simplifica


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


@pytest.mark.parametrize("titulo", ["Está\u200bgio", "TI\u202e", "<b>Estágio</b>", "＜b＞Estágio"])
def test_percebe_texto_escondido(titulo: str) -> None:
    assert esconde_texto(titulo)


@pytest.mark.parametrize("titulo", ["Estágio\n em\xa0TI", "<ESTÁGIO EM TI>", "Estágio em TI ❤️"])
def test_nao_confunde_enfeite_com_texto_escondido(titulo: str) -> None:
    assert not esconde_texto(titulo)


@pytest.mark.parametrize(
    ("titulo", "na_issue"),
    [
        ("Estágio em TI @fulano", "`Estágio em TI @fulano`"),
        ("Estágio em TI #1 e dono/projeto#2", "`Estágio em TI #1 e dono/projeto#2`"),
        ("**Estágio** em [TI](x)", "`**Estágio** em [TI](x)`"),
        ("Estágio` @fulano", "`Estágio' @fulano`"),
        ("Estágio｀ ＠fulano", "`Estágio' @fulano`"),
        ("Estágio\n\n@fulano", "`Estágio @fulano`"),
        ("Estágio https://golpe.example/a?b", "`Estágio https[:]//golpe[.]example/a?b`"),
        ("Estágio WWW.golpe.example", "`Estágio WWW[.]golpe[.]example`"),
        ("\u200b", "`(vazio)`"),
    ],
    ids=[
        "mencao",
        "numero-de-issue",
        "markdown",
        "crase",
        "crase-e-arroba-largos",
        "linha-nova",
        "link",
        "link-sem-https",
        "vazio",
    ],
)
def test_desarma_deixa_so_texto(titulo: str, na_issue: str) -> None:
    assert desarma(titulo) == na_issue


def test_desarma_corta_texto_longo() -> None:
    cortado = desarma("Estágio em Desenvolvimento " + "x" * 400)

    assert len(cortado) == 152
    assert cortado.endswith("x…`")

from dataclasses import replace

import pytest

from job_alert.gupy import le_vagas
from job_alert.link import DOMINIOS, confere_link, link_do_site, nome_do_site
from tests.falsos.gupy import vaga_da_gupy

VAGA = le_vagas({"data": [vaga_da_gupy(1)]}, {})[0]


@pytest.mark.parametrize(
    "link",
    [
        "https://exemplo.gupy.io/job/eyJqb2JJZCI6MTIzNDU2Nzh9=?jobBoardSource=gupy_portal",
        "https://exemplo.gupy.io/jobs/12345678",
        "https://vagas.empresa-exemplo.gupy.io/job/1",
        "https://portal.gupy.io",
        "https://gupy.io/",
    ],
)
def test_aceita_o_site_e_os_subdominios(link: str) -> None:
    assert link_do_site(link, DOMINIOS["gupy"])


@pytest.mark.parametrize(
    "link",
    [
        "",
        "exemplo.gupy.io/job/1",
        "http://exemplo.gupy.io/job/1",
        "javascript:alert(1)//https://exemplo.gupy.io",
        r"https://golpe.example\@vagas.gupy.io",
        "https://gupy.io@golpe.example/job/1",
        "https://gupy.io.golpe.example/job/1",
        "https://falsagupy.io/job/1",
        "https://exemplo.gupy-io/job/1",
        "https://golpe.example/gupy.io",
        "https://golpe.example?.gupy.io/",
        "https://golpe.example#.gupy.io/",
        "https://golpe.example%2f.gupy.io/",
        "https://exemplo.gupy.\u0131o/job/1",
        "https://exemplo.gup\u0443.io/job/1",
        "https://exemplo.gupy.io:8443/job/1",
        "https://exemplo.gupy.io/job/1\n",
        "https://exemplo.gupy.io/job/1 2",
        "https://exemplo.gupy.io/@fulano",
        "https://exemplo.gupy.io/job/1)",
        "https://exemplo.gupy.io/job/1) [Abrir](https://golpe.example",
        "https://exemplo.gupy.io/ir?url=https://golpe.example",
        "https://exemplo.gupy.io/" + "a" * 500,
    ],
    ids=[
        "vazio",
        "sem-https",
        "http",
        "javascript",
        "barra-invertida",
        "arroba",
        "dominio-na-frente",
        "dominio-parecido",
        "dominio-sem-ponto",
        "dominio-no-caminho",
        "dominio-na-consulta",
        "dominio-na-ancora",
        "barra-codificada",
        "i-sem-ponto",
        "letra-russa",
        "porta",
        "linha-nova",
        "espaco",
        "arroba-no-caminho",
        "parentese",
        "markdown",
        "endereco-dentro-do-link",
        "longo-demais",
    ],
)
def test_recusa_link_de_outro_lugar(link: str) -> None:
    assert not link_do_site(link, DOMINIOS["gupy"])


@pytest.mark.parametrize(
    ("link", "site"),
    [
        ("https://vagas.empresa-exemplo.com.br/vaga/1?id=2", "vagas.empresa-exemplo.com.br"),
        ("https://www.empresa.example/vaga", "empresa.example"),
        ("https://empresa.example", "empresa.example"),
    ],
)
def test_aceita_qualquer_site_na_vaga_da_ia_e_diz_o_nome(link: str, site: str) -> None:
    assert link_do_site(link, DOMINIOS["ia"])
    assert nome_do_site(link) == site


@pytest.mark.parametrize(
    "link",
    [
        "http://empresa.example/vaga",
        "https://localhost/vaga",
        "https://127.0.0.1/vaga",
        "https://empresa.example:8443/vaga",
        "https://gupy.io@golpe.example/vaga",
        r"https://golpe.example\@empresa.example/vaga",
        "https://empresa.example/vaga) [Abrir](https://golpe.example",
        "https://empresa.example/`@fulano",
        "https://empre\u0455a.example/vaga",
        "javascript:alert(1)",
    ],
)
def test_recusa_truque_no_link_da_ia(link: str) -> None:
    assert not link_do_site(link, DOMINIOS["ia"])


def test_vaga_com_link_recusado_chega_marcada_e_sem_ele() -> None:
    suspeita = replace(VAGA, link="https://golpe.example/job/1", marcas=("sem data",))

    assert confere_link(suspeita) == replace(
        VAGA, link="", marcas=("sem data", "link suspeito removido")
    )
    assert confere_link(VAGA) == VAGA

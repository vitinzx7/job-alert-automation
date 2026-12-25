import pytest

from tests.conftest import Roda
from tests.falsos.github import GitHubFalso
from tests.falsos.gupy import Defeito, GupyFalsa, vaga_da_gupy


def test_abre_uma_issue_com_as_vagas_novas(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [vaga_da_gupy(1), vaga_da_gupy(2), vaga_da_gupy(3)]
    github.branches["dados"] = {"enviadas.txt": b"gupy-2;2026-12-22\n"}

    rodada = roda()

    assert rodada.codigo == 0
    assert rodada.saida.endswith("Vagas enviadas no aviso: 2.\n")
    [issue] = github.issues
    assert issue["title"] == "2 vagas novas"
    assert "/job/1?" in issue["body"]
    assert "/job/2?" not in issue["body"]
    assert issue["body"].endswith("Aviso para @pessoa.")


def test_relogio_sem_vaga_nova_nao_avisa(github: GitHubFalso, roda: Roda) -> None:
    assert roda().codigo == 0
    assert github.issues == []


def test_botao_avisa_mesmo_sem_vaga_nova(github: GitHubFalso, roda: Roda) -> None:
    assert roda(evento="workflow_dispatch").codigo == 0
    assert [issue["title"] for issue in github.issues] == ["Nenhuma vaga nova"]


def test_problema_na_busca_aparece_no_aviso(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    gupy.defeitos = {2: Defeito(codigo=500)}

    roda('palavras = ["suporte", "redes"]\nestado = "SP"\nniveis = ["estagio"]')

    assert "Problemas nesta rodada: A Gupy respondeu com o erro 500." in github.issues[0]["body"]


def test_salva_so_depois_que_a_issue_abre(gupy: GupyFalsa, github: GitHubFalso, roda: Roda) -> None:
    gupy.vagas = [vaga_da_gupy(1)]

    assert roda().codigo == 0

    pedidos = [pedido for pedido, _ in github.pedidos]
    assert pedidos[-2:] == ["POST issues", "PUT contents/enviadas.txt"]
    assert github.branches["dados"]["enviadas.txt"].startswith(b"gupy-1;")


@pytest.mark.parametrize("codigo", [403, 410, 500])
def test_issue_que_falha_nao_salva_nada(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda, codigo: int
) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    github.defeitos = {"POST issues": codigo}

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.erro == f"O GitHub respondeu com o erro {codigo} ao pedido POST issues.\n"
    assert "enviadas.txt" not in github.branches["dados"]


def test_vaga_que_nao_foi_salva_repete_na_rodada_seguinte(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    github.defeitos = {"PUT contents/enviadas.txt": 500}
    assert roda().codigo == 1

    github.defeitos = {}
    assert roda().codigo == 0
    assert len(github.issues) == 2

    assert roda().codigo == 0
    assert len(github.issues) == 2


def test_mais_de_20_vagas_vao_em_dois_avisos(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [vaga_da_gupy(numero) for numero in range(1, 26)]
    gupy.vagas[-1]["applicationDeadline"] = "2100-01-01T00:00:00.000Z"

    assert roda().codigo == 0
    assert roda().codigo == 0

    primeira, segunda = github.issues
    assert primeira["title"] == "20 vagas novas"
    assert "Vagas que ficaram para o próximo aviso: 5." in primeira["body"]
    assert segunda["title"] == "5 vagas novas"
    assert primeira["body"].index("/job/25?") < primeira["body"].index("/job/1?")
    corpos = primeira["body"] + segunda["body"]
    assert all(f"/job/{numero}?" in corpos for numero in range(1, 26))
    assert github.branches["dados"]["enviadas.txt"].count(b"\n") == 25


def test_vaga_hostil_chega_marcada_e_sem_efeito(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [
        vaga_da_gupy(
            1,
            name="Estágio em Suporte de T\u200bI` @fulano #1 <b>já</b> https://golpe.example",
            careerPageName="Empresa [clique](https://golpe.example) @fulano",
            jobUrl=r"https://golpe.example\@vagas.gupy.io/job/1",
            publishedDate=None,
        )
    ]

    assert roda().codigo == 0

    assert github.issues[0]["body"] == (
        "1. `Estágio em Suporte de TI' @fulano #1 já https[:]//golpe[.]example`\n"
        "   `Empresa [clique](https[:]//golpe[.]example) @fulano`, `São Paulo`\n"
        "   Atenção: texto escondido no título, sem data, link suspeito removido.\n"
        "\n"
        "Aviso para @pessoa."
    )

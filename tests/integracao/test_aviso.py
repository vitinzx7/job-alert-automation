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

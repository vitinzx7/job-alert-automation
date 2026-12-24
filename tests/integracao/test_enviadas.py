from job_alert.enviadas import Enviadas, le_enviadas
from job_alert.github import conecta
from tests.conftest import Roda
from tests.falsos.github import GitHubFalso, versao
from tests.falsos.gupy import GupyFalsa

ARQUIVO = b"gupy-1;2026-12-22\ngupy-2;2026-12-23\n"


def test_le_o_arquivo_da_branch_dados(github: GitHubFalso) -> None:
    github.branches["dados"] = {"enviadas.txt": ARQUIVO * 10}

    enviadas = le_enviadas(conecta())

    assert len(enviadas.linhas) == 20
    assert enviadas.chaves == {"gupy-1", "gupy-2"}
    assert enviadas.versao == versao(ARQUIVO * 10)


def test_primeira_rodada_cria_a_branch_dados(github: GitHubFalso) -> None:
    assert le_enviadas(conecta()) == Enviadas()

    assert list(github.branches) == ["main", "dados"]
    assert list(github.branches["dados"]) == ["README.md"]
    commit = next(dados for pedido, dados in github.pedidos if pedido == "POST git/commits")
    assert commit["parents"] == []


def test_branch_que_ja_existe_fica_como_esta(github: GitHubFalso) -> None:
    github.branches["dados"] = {"outro.txt": b"fica"}

    assert le_enviadas(conecta()) == Enviadas()
    assert github.branches["dados"] == {"outro.txt": b"fica"}


def test_sem_permissao_para_gravar_a_rodada_para_antes_da_busca(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    github.defeitos = {"POST git/trees": 403}

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.erro == "O GitHub respondeu com o erro 403 ao pedido POST git/trees.\n"
    assert gupy.pedidos == []

from job_alert.enviadas import Enviadas, le_enviadas
from job_alert.github import conecta
from tests.falsos.github import GitHubFalso, versao

ARQUIVO = b"gupy-1;2026-12-22\ngupy-2;2026-12-23\n"


def test_le_o_arquivo_da_branch_dados(github: GitHubFalso) -> None:
    github.branches["dados"] = {"enviadas.txt": ARQUIVO * 10}

    enviadas = le_enviadas(conecta())

    assert len(enviadas.linhas) == 20
    assert enviadas.chaves == {"gupy-1", "gupy-2"}
    assert enviadas.versao == versao(ARQUIVO * 10)


def test_sem_arquivo_nenhuma_vaga_foi_enviada(github: GitHubFalso) -> None:
    assert le_enviadas(conecta()) == Enviadas()

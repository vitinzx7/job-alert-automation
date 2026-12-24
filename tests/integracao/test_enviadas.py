from datetime import date

import pytest

from job_alert.enviadas import Enviadas, le_enviadas, salva_enviadas
from job_alert.github import ErroDoGitHub, conecta
from job_alert.gupy import le_vagas
from job_alert.vaga import Vaga
from tests.conftest import Roda
from tests.falsos.github import GitHubFalso, versao
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy

ARQUIVO = b"gupy-1;2026-12-22\ngupy-2;2026-12-23\n"
HOJE = date(2026, 12, 24)


def vagas(*numeros: int) -> list[Vaga]:
    return le_vagas({"data": [vaga_da_gupy(numero) for numero in numeros]}, {})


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


def test_salva_as_vagas_novas_no_fim_do_arquivo(github: GitHubFalso) -> None:
    github.branches["dados"] = {"enviadas.txt": ARQUIVO}

    salva_enviadas(conecta(), le_enviadas(conecta()), vagas(3, 4), HOJE)

    assert github.branches["dados"]["enviadas.txt"] == (
        ARQUIVO + b"gupy-3;2026-12-24\ngupy-4;2026-12-24\n"
    )
    assert github.pedidos[-1][1]["message"] == "Vagas enviadas: 2"


def test_vaga_salva_na_primeira_rodada_ja_conta_na_segunda(github: GitHubFalso) -> None:
    salva_enviadas(conecta(), le_enviadas(conecta()), vagas(1), HOJE)

    assert le_enviadas(conecta()).chaves == {"gupy-1"}
    assert github.branches["main"] == {"README.md": b"# Vagas\n"}


def test_nao_apaga_o_que_mudou_depois_da_leitura(github: GitHubFalso) -> None:
    github.branches["dados"] = {"enviadas.txt": ARQUIVO}
    antes = le_enviadas(conecta())
    github.branches["dados"]["enviadas.txt"] += b"gupy-3;2026-12-24\n"

    with pytest.raises(ErroDoGitHub, match="erro 409"):
        salva_enviadas(conecta(), antes, vagas(4), HOJE)

    assert github.branches["dados"]["enviadas.txt"].endswith(b"gupy-3;2026-12-24\n")


def test_sem_vaga_nova_nao_grava_nada(github: GitHubFalso) -> None:
    salva_enviadas(conecta(), Enviadas(), [], HOJE)

    assert github.pedidos == []


@pytest.mark.parametrize("arquivo", [b"", b"\n\n"], ids=["vazio", "so-linha-em-branco"])
def test_arquivo_vazio_recebe_a_primeira_vaga(github: GitHubFalso, arquivo: bytes) -> None:
    github.branches["dados"] = {"enviadas.txt": arquivo}

    antes = le_enviadas(conecta())
    salva_enviadas(conecta(), antes, vagas(1), HOJE)

    assert antes.chaves == set()
    assert github.branches["dados"]["enviadas.txt"] == b"gupy-1;2026-12-24\n"


@pytest.mark.parametrize(
    ("arquivo", "erro"),
    [
        (b"gupy-1;2026-12-22\ngupy-2;2026-1", "A linha 2 do enviadas.txt está com defeito."),
        (b"\x00\xff\xfe", "Não deu para ler o enviadas.txt."),
        ("gupy-\u200b1;2026-12-22\n".encode(), "Não deu para ler o enviadas.txt."),
        (b"gupy-1;2026-12-22\n" * 60_000, "Não deu para ler o enviadas.txt."),
    ],
    ids=["cortado-no-meio", "nao-e-texto", "letra-invisivel", "mais-de-1-mb"],
)
def test_arquivo_corrompido_para_a_rodada_sem_mexer_nele(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda, arquivo: bytes, erro: str
) -> None:
    github.branches["dados"] = {"enviadas.txt": arquivo}

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.erro.startswith(erro)
    assert gupy.pedidos == []
    assert github.branches["dados"] == {"enviadas.txt": arquivo}

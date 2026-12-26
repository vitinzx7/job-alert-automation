import pytest

from tests.conftest import Roda
from tests.falsos.github import GitHubFalso
from tests.falsos.gupy import Defeito, GupyFalsa, vaga_da_gupy
from tests.falsos.ia import entrega, guarda, vaga_da_ia


def test_vagas_da_ia_vao_em_uma_issue_separada(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    entrega(github, "2026-12-26-1415", vaga_da_ia(1), vaga_da_ia(2))

    rodada = roda(evento="push")

    assert rodada.codigo == 0
    assert [issue["title"] for issue in github.issues] == ["[IA] 2 vagas novas", "1 vaga nova"]
    assert github.issues[0]["labels"] == ["ia"]
    assert github.issues[0]["body"].endswith("Aviso para @pessoa.")
    assert "labels" not in github.issues[1]
    assert github.branches["dados"]["enviadas-ia.txt"].count(b"\n") == 2
    assert github.branches["dados"]["enviadas.txt"].startswith(b"gupy-1;")
    assert rodada.saida.startswith(
        "A IA deixou 2 vagas em 1 entregas, 0 com defeito.\n"
        "Vagas da IA que ainda não foram enviadas: 2.\n"
    )


def test_vaga_da_ia_nao_repete(github: GitHubFalso, roda: Roda) -> None:
    entrega(github, "2026-12-26-1415", vaga_da_ia(1))
    roda()
    entrega(github, "2026-12-26-1515", vaga_da_ia(1, empresa="Outro nome"), vaga_da_ia(2))
    roda()
    roda()

    assert [issue["title"] for issue in github.issues] == ["[IA] 1 vaga nova"] * 2
    assert "/vaga/2)" in github.issues[1]["body"]
    assert "/vaga/1)" not in github.issues[1]["body"]


def test_mesma_vaga_na_busca_e_na_ia_chega_uma_vez(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.vagas = [vaga_da_gupy(1), vaga_da_gupy(2)]
    github.branches["dados"] = {"enviadas.txt": b"gupy-2;2026-12-22\n"}
    links = [f"https://exemplo.gupy.io/jobs/{numero}" for numero in (1, 2)]
    entrega(github, "2026-12-26-1415", *(vaga_da_ia(0, link=link) for link in links))

    assert roda().codigo == 0
    assert roda().codigo == 0

    assert [issue["title"] for issue in github.issues] == ["[IA] 1 vaga nova"]
    assert github.branches["dados"]["enviadas-ia.txt"].startswith(b"gupy-1;")


def test_sem_a_branch_da_ia_nada_muda(github: GitHubFalso, roda: Roda) -> None:
    rodada = roda()

    assert rodada.codigo == 0
    assert "IA" not in rodada.saida
    assert github.issues == []


@pytest.mark.parametrize(
    "conteudo",
    [b"[", b"\xff\xfe", b"{}", b"[" * 90_000, b'[{"titulo": "\\ud800"}]', b" " * 100_001 + b"[]"],
    ids=["cortado", "nao-e-texto", "nao-e-lista", "lista-dentro-de-lista", "incompleta", "grande"],
)
def test_entrega_com_defeito_avisa_uma_vez_e_nao_atrapalha_o_resto(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda, conteudo: bytes
) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    guarda(github, "2026-12-26-1415", conteudo)
    entrega(github, "2026-12-26-1515", vaga_da_ia(1))

    assert roda().codigo == 0
    assert roda().codigo == 0

    da_ia, da_busca = github.issues
    assert da_ia["title"] == "[IA] 1 vaga nova"
    assert "Não deu para ler a entrega 2026-12-26-1415 da IA." in da_ia["body"]
    assert da_busca["title"] == "1 vaga nova"


def test_so_defeito_tambem_avisa(github: GitHubFalso, roda: Roda) -> None:
    guarda(github, "2026-12-26-1415", b"[")

    assert roda().codigo == 0
    assert roda().codigo == 0

    [issue] = github.issues
    assert issue["title"] == "[IA] Nenhuma vaga nova"


def test_falha_na_ia_nao_impede_a_busca(gupy: GupyFalsa, github: GitHubFalso, roda: Roda) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    github.defeitos = {"GET git/trees/ia:ia": 500}

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.erro == "O GitHub respondeu com o erro 500 ao pedido GET git/trees/ia:ia.\n"
    assert [issue["title"] for issue in github.issues] == ["1 vaga nova"]


def test_gupy_fora_do_ar_nao_impede_as_vagas_da_ia(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda
) -> None:
    gupy.defeitos = {1: Defeito(codigo=403)}
    entrega(github, "2026-12-26-1415", vaga_da_ia(1))

    assert roda().codigo == 1
    assert [issue["title"] for issue in github.issues] == ["[IA] 1 vaga nova"]


def test_issue_da_ia_que_falha_nao_salva_nada(github: GitHubFalso, roda: Roda) -> None:
    entrega(github, "2026-12-26-1415", vaga_da_ia(1))
    github.defeitos = {"POST issues": 500}
    assert roda().codigo == 1
    assert "enviadas-ia.txt" not in github.branches["dados"]

    github.defeitos = {}
    assert roda().codigo == 0
    assert len(github.issues) == 1


def test_le_so_as_dez_entregas_mais_novas(github: GitHubFalso, roda: Roda) -> None:
    for hora in range(12):
        entrega(github, f"2026-12-26-{hora:02}00", vaga_da_ia(hora))
    github.branches["ia"] |= {"ia/vistas.txt": b"https://a.example", "ia/9.json": b"["}

    assert "A IA deixou 10 vagas em 10 entregas, 0 com defeito." in roda().saida
    corpo = github.issues[0]["body"]
    assert "/vaga/1)" not in corpo and "/vaga/2)" in corpo and "/vaga/11)" in corpo


def test_vaga_hostil_da_ia_chega_sem_efeito(github: GitHubFalso, roda: Roda) -> None:
    hostil = "TI` @fulano\n\n[clique](https://golpe.example) <b>já</b>"
    link = r"https://golpe.example\@vagas.example/1"
    campos = dict.fromkeys(("titulo", "empresa", "lugar", "motivo", "alerta"), hostil)
    entrega(github, "2026-12-26-1415", vaga_da_ia(1, link=link, **campos))

    assert roda().codigo == 0

    corpo = github.issues[0]["body"]
    limpo = "`TI' @fulano [clique](https[:]//golpe[.]example) já`"
    assert corpo.count(limpo) == corpo.count("@fulano") == 5
    assert "golpe.example" not in corpo
    assert "link suspeito removido" in corpo

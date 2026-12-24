import pytest

from job_alert.enviadas import ArquivoComDefeito, Enviadas, le_linhas, tira_repetidas
from job_alert.gupy import le_vagas
from tests.falsos.gupy import vaga_da_gupy


def test_chave_e_a_linha_sem_o_dia() -> None:
    enviadas = Enviadas(("gupy-1;2026-12-22", "gupy-2;2026-12-23"))

    assert enviadas.chaves == {"gupy-1", "gupy-2"}


def test_aceita_linha_vazia_e_espaco_sobrando() -> None:
    assert le_linhas("gupy-1;2026-12-22\r\n\r\n gupy-2;2026-12-23 ") == (
        "gupy-1;2026-12-22",
        "gupy-2;2026-12-23",
    )


@pytest.mark.parametrize(
    "linha",
    [
        "gupy-2",
        "gupy-2;",
        ";2026-12-23",
        "gupy-2;23/12/2026",
        "gupy-2;2026-12-23;gupy-3",
        "gupy 2;2026-12-23",
        "<<<<<<< HEAD",
    ],
)
def test_linha_com_defeito_diz_onde_esta(linha: str) -> None:
    with pytest.raises(ArquivoComDefeito, match=r"^A linha 3 do enviadas\.txt está com defeito\."):
        le_linhas(f"gupy-1;2026-12-22\n\n{linha}\n")


def test_tira_so_a_vaga_repetida() -> None:
    vagas = le_vagas({"data": [vaga_da_gupy(numero) for numero in (1, 12, 123)]}, {})

    novas = tira_repetidas(vagas, Enviadas(("gupy-12;2026-12-22",)))

    assert [vaga.chave for vaga in novas] == ["gupy-1", "gupy-123"]

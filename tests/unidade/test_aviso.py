from dataclasses import replace
from datetime import date

import pytest

from job_alert.aviso import MAXIMO_POR_AVISO, mais_urgentes_primeiro, monta_aviso
from job_alert.gupy import le_vagas
from job_alert.link import MAIOR_LINK
from tests.falsos.gupy import vaga_da_gupy

VAGA = le_vagas({"data": [vaga_da_gupy(1, publishedDate="2026-12-23T01:00:00.000Z")]}, {})[0]


def test_mostra_a_vaga_e_chama_o_dono() -> None:
    assert monta_aviso([VAGA], 0, [], "pessoa") == {
        "title": "1 vaga nova",
        "body": (
            "1. `Estágio em Suporte de TI`\n"
            "   `Empresa Exemplo`, `São Paulo`\n"
            "   Publicada em 22/12/2026\n"
            "   [Abrir a vaga](https://exemplo.gupy.io/job/1?jobBoardSource=gupy_portal)\n"
            "\n"
            "Aviso para @pessoa."
        ),
    }


def test_mostra_o_prazo() -> None:
    corpo = monta_aviso([replace(VAGA, prazo=date(2026, 12, 28))], 0, [], "pessoa")["body"]

    assert "   Inscrição até 28/12/2026\n   Publicada em 22/12/2026\n" in corpo


def test_aviso_da_ia_tem_marca_no_titulo_e_diz_o_site() -> None:
    vaga = replace(
        VAGA,
        site="ia",
        link="https://www.vagas.example/1",
        motivo="Aceita ADS.",
        alerta="A página não diz a empresa.",
    )

    aviso = monta_aviso([vaga], 0, [], "pessoa", da_ia=True)

    assert aviso["title"] == "[IA] 1 vaga nova"
    assert aviso["labels"] == ["ia"]
    assert (
        "   Por que combina: `Aceita ADS.`\n"
        "   Confira antes: `A página não diz a empresa.`\n"
        "   [Abrir a vaga em vagas.example](https://www.vagas.example/1)\n"
    ) in aviso["body"]


def test_vaga_que_fecha_antes_vem_primeiro() -> None:
    prazos = [None, date(2027, 1, 5), date(2026, 12, 28), None]
    vagas = [replace(VAGA, numero=str(n), prazo=prazo) for n, prazo in enumerate(prazos)]

    assert [vaga.numero for vaga in mais_urgentes_primeiro(vagas)] == ["2", "1", "0", "3"]


def test_mostra_a_duvida_e_esconde_o_que_falta() -> None:
    incompleta = replace(
        VAGA, estado="", remota=True, publicada=None, link="", marcas=("sem data", "confira")
    )

    assert monta_aviso([incompleta], 0, [], "pessoa")["body"] == (
        "1. `Estágio em Suporte de TI`\n"
        "   `Empresa Exemplo`, remota\n"
        "   Atenção: sem data, confira.\n"
        "\n"
        "Aviso para @pessoa."
    )


@pytest.mark.parametrize(
    ("quantas", "titulo"), [(0, "Nenhuma vaga nova"), (1, "1 vaga nova"), (2, "2 vagas novas")]
)
def test_titulo_diz_quantas_vagas(quantas: int, titulo: str) -> None:
    assert monta_aviso([VAGA] * quantas, 0, [], "pessoa")["title"] == titulo


def test_conta_o_que_ficou_de_fora_e_o_que_deu_errado() -> None:
    corpo = monta_aviso([VAGA], 3, ["A Gupy não respondeu.", "Outro problema."], "pessoa")["body"]

    assert "Vagas que ficaram para o próximo aviso: 3.\n" in corpo
    assert "Problemas nesta rodada: A Gupy não respondeu. Outro problema.\n" in corpo


def test_texto_da_vaga_fica_dentro_de_crases() -> None:
    hostil = "TI` @fulano\n\n# <b>título</b>"
    vaga = replace(VAGA, titulo=hostil, empresa=hostil, estado=hostil)

    corpo = monta_aviso([vaga], 0, [], "pessoa")["body"]

    assert corpo.count("`TI' @fulano # título`") == corpo.count("@fulano") == 3


def test_aviso_cheio_cabe_no_limite_do_github() -> None:
    enorme = replace(
        VAGA,
        titulo="t" * 9000,
        empresa="e" * 9000,
        estado="s" * 9000,
        link="https://gupy.io/".ljust(MAIOR_LINK, "a"),
        marcas=("m" * 50,) * 4,
        motivo="o" * 9000,
        alerta="a" * 9000,
    )

    corpo = monta_aviso([enorme] * MAXIMO_POR_AVISO, 0, ["p" * 100] * 5, "pessoa")["body"]

    assert len(corpo) < 65_536

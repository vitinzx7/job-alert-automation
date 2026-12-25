from datetime import UTC, date, datetime
from typing import Any

import pytest

from job_alert.configuracao import Configuracao
from job_alert.gupy import FormatoMudou, le_vagas, monta_filtros
from job_alert.vaga import Vaga
from tests.falsos.gupy import vaga_da_gupy

NO_ESTADO = {"jobName": "suporte", "state": "São Paulo"}


def le_uma(vaga: dict[str, Any], filtro: dict[str, str] = NO_ESTADO) -> Vaga:
    [lida] = le_vagas({"data": [vaga]}, filtro)
    return lida


def test_le_os_campos_da_vaga() -> None:
    data = "2026-12-23T12:00:00.000Z"
    lida = le_uma(vaga_da_gupy(12345678, workplaceType="remote", state="", publishedDate=data))

    assert lida == Vaga(
        site="gupy",
        numero="12345678",
        titulo="Estágio em Suporte de TI",
        empresa="Empresa Exemplo",
        estado="",
        remota=True,
        publicada=datetime(2026, 12, 23, 12, tzinfo=UTC),
        descricao="Atender chamados e cuidar dos computadores.",
        link="https://exemplo.gupy.io/job/12345678?jobBoardSource=gupy_portal",
    )


def test_cada_palavra_busca_no_estado_e_em_vaga_remota() -> None:
    config = Configuracao(("suporte", "ti"), "São Paulo", True, ("estagio",))

    assert monta_filtros(config) == [
        {"jobName": "suporte", "state": "São Paulo"},
        {"jobName": "ti", "state": "São Paulo"},
        {"jobName": "suporte", "workplaceType": "remote"},
        {"jobName": "ti", "workplaceType": "remote"},
    ]
    assert len(monta_filtros(config)) == config.buscas


@pytest.mark.parametrize("vazia", [None, ""])
def test_vaga_sem_data_e_aceita(vazia: str | None) -> None:
    assert le_uma(vaga_da_gupy(1, publishedDate=vazia)).publicada is None


def test_data_sem_fuso_e_lida_como_utc() -> None:
    lida = le_uma(vaga_da_gupy(1, publishedDate="2026-12-23"))

    assert lida.publicada == datetime(2026, 12, 23, tzinfo=UTC)


@pytest.mark.parametrize(
    ("escrito", "prazo"),
    [
        ("2026-12-28T00:00:00.000Z", date(2026, 12, 28)),
        ("1970-01-01T00:00:00.000Z", None),
        (None, None),
    ],
    ids=["com-prazo", "ano-de-1970", "vazio"],
)
def test_le_o_prazo_sem_mudar_o_dia(escrito: str | None, prazo: date | None) -> None:
    assert le_uma(vaga_da_gupy(1, applicationDeadline=escrito)).prazo == prazo


def test_vaga_sem_o_campo_do_prazo_e_aceita() -> None:
    vaga = vaga_da_gupy(1)
    del vaga["applicationDeadline"]

    assert le_uma(vaga).prazo is None


@pytest.mark.parametrize(
    "campo",
    ["id", "name", "careerPageName", "state", "publishedDate", "description", "jobUrl"],
)
def test_campo_que_sumiu_para_com_erro(campo: str) -> None:
    vaga = vaga_da_gupy(1)
    del vaga[campo]

    with pytest.raises(FormatoMudou, match=f"sem o campo {campo}"):
        le_uma(vaga)


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("id", "abc"),
        ("name", 10),
        ("jobUrl", ["https"]),
        ("publishedDate", "ontem"),
        ("applicationDeadline", "amanhã"),
    ],
)
def test_campo_que_mudou_de_tipo_para_com_erro(campo: str, valor: Any) -> None:
    with pytest.raises(FormatoMudou, match=f"campo {campo}"):
        le_uma(vaga_da_gupy(1, **{campo: valor}))


@pytest.mark.parametrize("resposta", [{}, {"jobs": []}, {"data": None}, [], {"data": ["vaga"]}])
def test_resposta_sem_lista_de_vagas_para_com_erro(resposta: Any) -> None:
    with pytest.raises(FormatoMudou):
        le_vagas(resposta, NO_ESTADO)


def test_busca_por_vaga_remota_exige_o_workplacetype() -> None:
    vaga = vaga_da_gupy(1)
    del vaga["workplaceType"]

    with pytest.raises(FormatoMudou, match="sem o campo workplaceType"):
        le_uma(vaga, {"jobName": "suporte", "workplaceType": "remote"})

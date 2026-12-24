from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from job_alert.configuracao import Configuracao
from job_alert.filtro import filtra
from job_alert.vaga import Vaga

AGORA = datetime(2026, 12, 24, 12, tzinfo=UTC)
CONFIG = Configuracao(
    palavras=("suporte", "estagio"),
    estado="São Paulo",
    remoto=True,
    niveis=("estagio", "junior"),
)


def passa(config: Configuracao = CONFIG, **campos: Any) -> bool:
    padrao: dict[str, Any] = {
        "site": "gupy",
        "numero": "1",
        "titulo": "Estágio em Suporte de TI",
        "empresa": "Empresa Exemplo",
        "estado": "São Paulo",
        "remota": False,
        "publicada": AGORA - timedelta(days=1),
        "descricao": "",
        "link": "https://exemplo.gupy.io/job/1",
    }
    return bool(filtra([Vaga(**(padrao | campos))], config, AGORA))


@pytest.mark.parametrize(
    "titulo",
    [
        "Estagiário(a) de TI",
        "ESTÁGIO-TI",
        "ESTAGIO_TI_2027",
        "Programa de Estágio: TI",
        "Analista de TI Jr.",
        "Analista de TI Júnior/Pleno",
        "Suporte N1",
        "Suporte Nível I",
    ],
)
def test_nivel_pedido_passa(titulo: str) -> None:
    assert passa(titulo=titulo)


@pytest.mark.parametrize(
    "titulo",
    [
        "Analista de TI Pleno",
        "Suporte Nível II",
        "Suporte N10",
        "Trainee de TI",
        "Analista de Comunicação Interna de TI",
    ],
)
def test_outro_nivel_nao_passa(titulo: str) -> None:
    assert not passa(titulo=titulo)


def test_lugar_e_o_estado_ou_vaga_remota() -> None:
    assert passa(estado="Sao Paulo")
    assert passa(estado="", remota=True)
    assert not passa(estado="Goiás")
    assert not passa(estado="")


def test_vaga_remota_so_passa_quando_a_pessoa_pede() -> None:
    config = Configuracao(("suporte",), "São Paulo", False, ("estagio",))

    assert not passa(config, estado="", remota=True)
    assert passa(config, remota=True)


def test_configuracao_sem_estado_nao_aceita_vaga_presencial_sem_estado() -> None:
    config = Configuracao(("suporte",), "", True, ("estagio",))

    assert not passa(config, estado="")


def test_vaga_passa_ate_60_dias_depois_de_publicada() -> None:
    assert passa(publicada=AGORA - timedelta(days=60))
    assert not passa(publicada=AGORA - timedelta(days=60, seconds=1))

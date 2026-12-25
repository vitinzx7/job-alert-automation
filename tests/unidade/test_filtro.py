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


def marcas(config: Configuracao = CONFIG, **campos: Any) -> tuple[str, ...] | None:
    """Devolve as marcas da vaga, ou None quando ela não passa no filtro."""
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
    escolhidas = filtra([Vaga(**(padrao | campos))], config, AGORA)
    return escolhidas[0].marcas if escolhidas else None


def passa(config: Configuracao = CONFIG, **campos: Any) -> bool:
    return marcas(config, **campos) is not None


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
        "Suporte L1",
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
        "Suporte L10",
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


@pytest.mark.parametrize(
    "titulo",
    [
        "Estágio em Infraestrutura de TI",
        "Estágio T.I.",
        "Estágio - Ciência de Dados",
        "Estágio em Redes",
        "Estágio em Redes Sociais e TI",
        "Desenvolvedora Fullstack Jr",
        "Pessoa Desenvolvedora Back-end Júnior",
        "Dev .NET Júnior",
        "Programador C# Jr",
        "Help-Desk Júnior",
    ],
)
def test_titulo_de_ti_passa_sem_marca(titulo: str) -> None:
    assert marcas(titulo=titulo) == ()


@pytest.mark.parametrize(
    "titulo",
    [
        "Estágio em Nutrição",
        "Estágio em Tintas",
        "Estágio em Redes Sociais",
        "Estágio em Segurança do Trabalho",
        "Suporte Comercial Júnior",
    ],
)
def test_titulo_de_outra_area_nao_passa(titulo: str) -> None:
    assert not passa(titulo=titulo)


@pytest.mark.parametrize(
    ("descricao", "esperadas"),
    [
        ("Cursos: Ciência da Computação ou Administração.", ("confira se é de TI",)),
        ("Cursando ADS ou áreas afins.", ("confira se é de TI",)),
        ("Cursando Direito.", None),
        ("Cursando Marketing, com experiência em Google Ads.", None),
    ],
    ids=["curso", "sigla-do-curso", "outro-curso", "google-ads"],
)
def test_titulo_que_nao_diz_a_area_depende_do_curso_na_descricao(
    descricao: str, esperadas: tuple[str, ...] | None
) -> None:
    assert marcas(titulo="Banco de Talentos - Estágio", descricao=descricao) == esperadas


def test_palavra_pedida_vale_como_area_menos_a_de_nivel() -> None:
    config = Configuracao(("geoprocessamento", "estágio"), "São Paulo", False, ("estagio",))

    assert marcas(config, titulo="Estágio em Geoprocessamento") == ()
    assert not passa(config, titulo="Estágio em Direito")


def test_vaga_sem_data_passa_marcada() -> None:
    assert marcas(publicada=None) == ("sem data",)


def test_filtro_mantem_a_marca_que_a_vaga_ja_tinha() -> None:
    assert marcas(publicada=None, marcas=("texto escondido no título",)) == (
        "texto escondido no título",
        "sem data",
    )

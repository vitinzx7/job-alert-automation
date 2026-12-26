import json
from base64 import b64encode
from datetime import date
from typing import Any

import pytest

from job_alert.ia import codigo_do_link, le_entrega, numero_da_gupy
from tests.falsos.ia import vaga_da_ia


def le(*vagas: Any) -> Any:
    return le_entrega(json.dumps(vagas))


def test_le_a_vaga_inteira() -> None:
    [vaga] = le(vaga_da_ia(1, prazo="2026-12-28"))

    assert vaga.site == "ia"
    assert (vaga.titulo, vaga.empresa, vaga.estado) == ("Estágio em Redes", "Empresa", "Campinas")
    assert (vaga.motivo, vaga.alerta) == ("Aceita ADS.", "")
    assert vaga.publicada and vaga.publicada.date() == date(2026, 12, 20)
    assert vaga.prazo == date(2026, 12, 28)


def test_so_titulo_empresa_e_link_sao_obrigatorios() -> None:
    [vaga] = le({"titulo": "Estágio", "empresa": "Empresa", "link": "https://a.example/1"})

    assert (vaga.estado, vaga.motivo, vaga.alerta) == ("", "", "")
    assert vaga.publicada is None and vaga.prazo is None


@pytest.mark.parametrize("dia", ["20/12/2026", "ontem", "2026-13-01", "", 20261220, None])
def test_data_que_nao_da_para_ler_nao_derruba_a_vaga(dia: Any) -> None:
    [vaga] = le(vaga_da_ia(1, publicada=dia, prazo=dia))

    assert vaga.publicada is None and vaga.prazo is None


@pytest.mark.parametrize(
    "vagas",
    [
        ["texto"],
        [vaga_da_ia(1), {"titulo": "Estágio"}],
        [vaga_da_ia(1, titulo="  ")],
        [vaga_da_ia(1, empresa=None)],
        [vaga_da_ia(1, link=5)],
        [vaga_da_ia(1, motivo=["a"])],
    ],
)
def test_recusa_entrega_fora_do_formato(vagas: list[Any]) -> None:
    with pytest.raises(ValueError):
        le(*vagas)


@pytest.mark.parametrize("texto", ["", "{}", "null", "[", '{"vagas": []}'])
def test_recusa_o_que_nao_e_lista(texto: str) -> None:
    with pytest.raises(ValueError):
        le_entrega(texto)


def test_marca_texto_escondido() -> None:
    [vaga] = le(vaga_da_ia(1, titulo="Está\u200bgio em <b>Redes</b>"))

    assert vaga.titulo == "Estágio em Redes"
    assert vaga.marcas == ("texto escondido no título",)


@pytest.mark.parametrize(
    "caminho",
    [
        "jobs/12345678",
        "job/12345678?jobBoardSource=gupy_portal",
        "job/" + b64encode(b'{"jobId":12345678,"source":"gupy_portal"}').decode(),
        "job/" + b64encode(b'{"jobId":12345678}').decode().rstrip("=") + "?a=1",
    ],
)
def test_vaga_da_gupy_ganha_a_mesma_chave_da_busca(caminho: str) -> None:
    [vaga] = le(vaga_da_ia(1, link=f"https://exemplo.gupy.io/{caminho}"))

    assert vaga.chave == "gupy-12345678"


@pytest.mark.parametrize(
    "link",
    [
        "https://golpe.example/jobs/1",
        "https://exemplo.gupy.io/",
        "https://exemplo.gupy.io/job/eyJ",
        "https://exemplo.gupy.io/job/" + b64encode(b'{"outro":1}').decode(),
        "https://exemplo.gupy.io/job/" + b64encode(b'{"jobId":null}').decode(),
    ],
)
def test_link_sem_numero_da_gupy(link: str) -> None:
    assert numero_da_gupy(link) == ""


def test_o_mesmo_anuncio_tem_um_codigo_so() -> None:
    iguais = [
        "https://a.example/Vaga?id=1",
        "https://a.example/vaga/?id=1",
        "https://a.example/vaga?utm_source=x&id=1&gclid=2",
        "https://www.a.example/vaga?id=1",
        "https://www2.a.example/vaga?id=1",
    ]

    assert len({codigo_do_link(link) for link in iguais}) == 1
    assert codigo_do_link("https://a.example/vaga?id=2") != codigo_do_link(iguais[0])

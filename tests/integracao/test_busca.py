import json
import time
from itertools import pairwise

import pytest

from job_alert import gupy as busca_na_gupy
from job_alert.configuracao import Configuracao
from job_alert.gupy import Ritmo, busca
from tests.falsos.gupy import Defeito, GupyFalsa, vaga_da_gupy

CONFIG = Configuracao(
    palavras=("suporte", "dados"),
    estado="São Paulo",
    remoto=True,
    niveis=("estagio",),
)
RAPIDO = Ritmo(pausa=0, espera=5)


def test_lista_as_vagas_da_gupy_falsa(gupy: GupyFalsa) -> None:
    gupy.vagas = [
        vaga_da_gupy(1, name="Estágio em Suporte de TI"),
        vaga_da_gupy(2, name="Estágio em Ciência de Dados"),
        vaga_da_gupy(3, name="Suporte Júnior", state="", workplaceType="remote"),
        vaga_da_gupy(4, name="Suporte Júnior", state="Minas Gerais"),
        vaga_da_gupy(5, name="Estágio em Direito"),
    ]

    achado = busca(CONFIG, gupy.endereco, RAPIDO)

    assert [(vaga.chave, vaga.titulo) for vaga in achado.vagas] == [
        ("gupy-1", "Estágio em Suporte de TI"),
        ("gupy-2", "Estágio em Ciência de Dados"),
        ("gupy-3", "Suporte Júnior"),
    ]
    assert achado.respostas == 4
    assert achado.problemas == ()


def test_pede_a_primeira_pagina_e_se_identifica(gupy: GupyFalsa) -> None:
    busca(CONFIG, gupy.endereco, RAPIDO)

    primeiro = gupy.pedidos[0]
    assert len(gupy.pedidos) == 4
    assert primeiro.agente == "job-alert-automation"
    assert primeiro.parametros == {
        "jobName": "suporte",
        "state": "São Paulo",
        "limit": "50",
        "offset": "0",
    }


def test_vaga_achada_por_duas_palavras_aparece_uma_vez(gupy: GupyFalsa) -> None:
    gupy.vagas = [vaga_da_gupy(1, name="Suporte a Banco de Dados", workplaceType="remote")]

    assert len(busca(CONFIG, gupy.endereco, RAPIDO).vagas) == 1


def test_espera_entre_um_pedido_e_outro(gupy: GupyFalsa) -> None:
    busca(CONFIG, gupy.endereco, Ritmo(pausa=0.05, espera=5))

    horas = [pedido.hora for pedido in gupy.pedidos]
    assert all(depois - antes >= 0.05 for antes, depois in pairwise(horas))


@pytest.mark.parametrize("codigo", [403, 429])
def test_bloqueio_larga_o_site_e_fica_com_o_que_ja_veio(gupy: GupyFalsa, codigo: int) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    gupy.defeitos = {2: Defeito(codigo=codigo)}

    achado = busca(CONFIG, gupy.endereco, RAPIDO)

    assert len(gupy.pedidos) == 2
    assert [vaga.chave for vaga in achado.vagas] == ["gupy-1"]
    assert achado.problemas == (f"A Gupy respondeu com o erro {codigo}.",)


@pytest.mark.parametrize(
    ("defeito", "problema"),
    [
        (Defeito(codigo=500), "A Gupy respondeu com o erro 500."),
        (Defeito(demora=1), "A Gupy não respondeu."),
        (Defeito(corpo=b"<html>"), "A Gupy mandou uma resposta que não deu para ler."),
    ],
    ids=["erro-500", "demora", "pagina-html"],
)
def test_falha_em_uma_busca_nao_para_as_outras(
    gupy: GupyFalsa, defeito: Defeito, problema: str
) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    gupy.defeitos = {2: defeito}

    achado = busca(CONFIG, gupy.endereco, Ritmo(pausa=0, espera=0.3))

    assert len(gupy.pedidos) == 4
    assert achado.respostas == 3
    assert achado.problemas == (problema,)


def test_site_fora_do_ar() -> None:
    with GupyFalsa() as desligada:
        endereco = desligada.endereco

    achado = busca(CONFIG, endereco, RAPIDO)

    assert achado.respostas == 0
    assert achado.problemas == ("A Gupy não respondeu.",)


@pytest.mark.parametrize(
    "defeito",
    [Defeito(demora=3), Defeito(conta_gotas=0.05)],
    ids=["demora-para-comecar", "manda-um-byte-por-vez"],
)
def test_site_lento_nao_prende_a_busca(gupy: GupyFalsa, defeito: Defeito) -> None:
    gupy.vagas = [vaga_da_gupy(1)]
    gupy.defeitos = {1: defeito}
    inicio = time.monotonic()

    achado = busca(CONFIG, gupy.endereco, Ritmo(pausa=0, espera=0.3))

    assert time.monotonic() - inicio < 2
    assert achado.respostas == 3


def test_resposta_grande_demais_e_recusada(
    gupy: GupyFalsa, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(busca_na_gupy, "MAIOR_RESPOSTA", 1000)
    gupy.vagas = [vaga_da_gupy(1, description="a" * 1000)]

    achado = busca(CONFIG, gupy.endereco, RAPIDO)

    assert achado.vagas == ()
    assert achado.problemas == ("A Gupy mandou uma resposta que não deu para ler.",)


def test_prazo_acaba_e_a_busca_fica_com_o_que_ja_veio(gupy: GupyFalsa) -> None:
    gupy.vagas = [vaga_da_gupy(1)]

    achado = busca(CONFIG, gupy.endereco, Ritmo(pausa=0.3, espera=0.3, prazo=0.5))

    assert len(gupy.pedidos) == 1
    assert [vaga.chave for vaga in achado.vagas] == ["gupy-1"]
    assert achado.problemas == ("A busca na Gupy demorou demais e parou antes do fim.",)


def test_avisa_quando_a_gupy_ignora_o_filtro(gupy: GupyFalsa) -> None:
    fora_do_filtro = json.dumps({"data": [vaga_da_gupy(1, state="Minas Gerais")]}).encode()
    gupy.defeitos = {1: Defeito(corpo=fora_do_filtro), 3: Defeito(corpo=fora_do_filtro)}

    achado = busca(CONFIG, gupy.endereco, RAPIDO)

    assert achado.problemas == ("A Gupy trouxe vagas fora do filtro, então podem faltar vagas.",)

from itertools import pairwise

from job_alert.configuracao import Configuracao
from job_alert.gupy import Ritmo, busca
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy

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

    vagas = busca(CONFIG, gupy.endereco, RAPIDO)

    assert [(vaga.chave, vaga.titulo) for vaga in vagas] == [
        ("gupy-1", "Estágio em Suporte de TI"),
        ("gupy-2", "Estágio em Ciência de Dados"),
        ("gupy-3", "Suporte Júnior"),
    ]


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

    assert len(busca(CONFIG, gupy.endereco, RAPIDO)) == 1


def test_espera_entre_um_pedido_e_outro(gupy: GupyFalsa) -> None:
    busca(CONFIG, gupy.endereco, Ritmo(pausa=0.05, espera=5))

    horas = [pedido.hora for pedido in gupy.pedidos]
    assert all(depois - antes >= 0.05 for antes, depois in pairwise(horas))

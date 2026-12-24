from datetime import UTC, datetime

from job_alert.configuracao import Configuracao
from job_alert.filtro import filtra
from job_alert.gupy import Ritmo, busca
from job_alert.vaga import limpa_vaga
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy

CONFIG = Configuracao(("ti", "estagio"), "São Paulo", False, ("estagio",))


def test_vaga_com_texto_escondido_sai_marcada(gupy: GupyFalsa) -> None:
    gupy.vagas = [
        vaga_da_gupy(1, name="Estágio em T\u200bI <b>urgente</b>"),
        vaga_da_gupy(2, name="Estágio em TI"),
        vaga_da_gupy(3, name="Estágio em Direito"),
    ]

    achado = busca(CONFIG, gupy.endereco, Ritmo(pausa=0))
    escolhidas = filtra(map(limpa_vaga, achado.vagas), CONFIG, datetime.now(UTC))

    assert {vaga.titulo: vaga.marcas for vaga in escolhidas} == {
        "Estágio em TI urgente": ("texto escondido no título",),
        "Estágio em TI": (),
    }

from job_alert.configuracao import Configuracao
from job_alert.gupy import Ritmo, busca
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy


def test_vaga_sem_workplacetype_nao_para_a_busca_por_estado(gupy: GupyFalsa) -> None:
    """Em 23/12/2026, 2 de 320 vagas da Gupy vieram sem esse campo."""
    incompleta = vaga_da_gupy(1)
    del incompleta["workplaceType"]
    gupy.vagas = [incompleta, vaga_da_gupy(2)]
    config = Configuracao(("suporte",), "São Paulo", False, ("estagio",))

    assert len(busca(config, gupy.endereco, Ritmo(pausa=0)).vagas) == 2

from tests.conftest import Roda
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy


def test_letra_invisivel_no_titulo_nao_faz_a_vaga_sumir(gupy: GupyFalsa, roda: Roda) -> None:
    """Num teste de 23/12/2026, o filtro vinha antes da limpeza e perdia esta vaga."""
    gupy.vagas = [vaga_da_gupy(1, name="Está\u200bgio em Redes")]

    rodada = roda('palavras = ["redes"]\nestado = "SP"\nniveis = ["estagio"]')

    assert rodada.codigo == 0
    assert "Passaram 1 no filtro, 1 com dúvida." in rodada.saida

import pytest

from job_alert.__main__ import main
from job_alert.gupy import Ritmo
from tests.falsos.gupy import GupyFalsa, vaga_da_gupy


def test_letra_invisivel_no_titulo_nao_faz_a_vaga_sumir(
    gupy: GupyFalsa, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Num teste de 23/12/2026, o filtro vinha antes da limpeza e perdia esta vaga."""
    monkeypatch.setenv("CONFIG", 'palavras = ["redes"]\nestado = "SP"\nniveis = ["estagio"]')
    gupy.vagas = [vaga_da_gupy(1, name="Está\u200bgio em Redes")]

    assert main(gupy.endereco, Ritmo(pausa=0)) == 0
    assert "Passaram 1 no filtro, 1 com dúvida." in capsys.readouterr().out

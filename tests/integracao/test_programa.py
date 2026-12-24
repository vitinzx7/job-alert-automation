import os
import subprocess
import sys
from pathlib import Path

import pytest

from job_alert.__main__ import main
from job_alert.gupy import Ritmo
from tests.falsos.gupy import Defeito, GupyFalsa, vaga_da_gupy

RAIZ = Path(__file__).parents[2]
CONFIG = 'palavras = ["suporte"]\nestado = "SP"\nniveis = ["estagio"]'


def roda_o_programa(pasta: Path, configuracao: str) -> subprocess.CompletedProcess[str]:
    (pasta / "config.toml").write_text(configuracao, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "job_alert"],
        cwd=pasta,
        env={**os.environ, "PYTHONPATH": str(RAIZ), "CONFIG": ""},
        capture_output=True,
        text=True,
        check=False,
    )


def test_configuracao_vazia_termina_sem_erro_e_diz_o_que_falta(tmp_path: Path) -> None:
    rodada = roda_o_programa(tmp_path, "palavras = []")

    assert rodada.returncode == 0, rodada.stderr
    assert "Falta preencher na configuração: palavras, estado ou remoto, niveis." in rodada.stdout


def test_configuracao_com_defeito_termina_com_erro(tmp_path: Path) -> None:
    rodada = roda_o_programa(tmp_path, "palavras = suporte")

    assert rodada.returncode == 1
    assert rodada.stderr.startswith("A configuração tem um erro de escrita na linha 1.")


def test_registro_mostra_so_contagens(
    gupy: GupyFalsa, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CONFIG", CONFIG)
    gupy.vagas = [vaga_da_gupy(1), vaga_da_gupy(2, name="Analista de Suporte Sênior")]

    assert main(gupy.endereco, Ritmo(pausa=0)) == 0
    assert capsys.readouterr().out == (
        "A Gupy respondeu 1 de 1 buscas e trouxe 2 vagas.\nPassaram 1 no filtro, 0 com dúvida.\n"
    )


def test_campo_que_sumiu_termina_com_erro(
    gupy: GupyFalsa, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CONFIG", CONFIG)
    sem_link = vaga_da_gupy(1)
    del sem_link["jobUrl"]
    gupy.vagas = [sem_link]

    assert main(gupy.endereco, Ritmo(pausa=0)) == 1
    assert capsys.readouterr().err == "Uma vaga da Gupy veio sem o campo jobUrl.\n"


def test_nenhum_site_respondendo_termina_com_erro(
    gupy: GupyFalsa, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CONFIG", CONFIG)
    gupy.defeitos = {1: Defeito(codigo=403)}

    assert main(gupy.endereco, Ritmo(pausa=0)) == 1
    saida = capsys.readouterr()
    assert saida.out == "A Gupy respondeu 0 de 1 buscas e trouxe 0 vagas.\n"
    assert saida.err == "Nenhum site respondeu. A Gupy respondeu com o erro 403.\n"

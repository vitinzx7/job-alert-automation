import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import Roda
from tests.falsos.github import GitHubFalso
from tests.falsos.gupy import Defeito, GupyFalsa, vaga_da_gupy

RAIZ = Path(__file__).parents[2]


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


def test_registro_mostra_so_contagens(gupy: GupyFalsa, roda: Roda) -> None:
    gupy.vagas = [vaga_da_gupy(1), vaga_da_gupy(2, name="Analista de Suporte Sênior")]

    rodada = roda()

    assert rodada.codigo == 0
    assert rodada.saida == (
        "A Gupy respondeu 1 de 1 buscas e trouxe 2 vagas.\n"
        "Passaram 1 no filtro, 0 com dúvida.\n"
        "Vagas que ainda não foram enviadas: 1.\n"
        "Vagas enviadas no aviso: 1.\n"
    )


def test_vaga_repetida_e_barrada(gupy: GupyFalsa, github: GitHubFalso, roda: Roda) -> None:
    gupy.vagas = [vaga_da_gupy(1), vaga_da_gupy(2), vaga_da_gupy(3)]
    github.branches["dados"] = {"enviadas.txt": b"gupy-1;2026-12-22\ngupy-3;2026-12-23\n"}

    rodada = roda()

    assert rodada.codigo == 0
    assert "Passaram 3 no filtro, 0 com dúvida.\n" in rodada.saida
    assert "Vagas que ainda não foram enviadas: 1.\n" in rodada.saida


@pytest.mark.parametrize("codigo", [403, 429, 500])
def test_sem_ler_as_enviadas_a_rodada_para_antes_da_busca(
    gupy: GupyFalsa, github: GitHubFalso, roda: Roda, codigo: int
) -> None:
    github.defeitos = {"GET contents/enviadas.txt": codigo}

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.erro.startswith(f"O GitHub respondeu com o erro {codigo} ao pedido GET")
    assert gupy.pedidos == []


def test_campo_que_sumiu_termina_com_erro(gupy: GupyFalsa, roda: Roda) -> None:
    sem_link = vaga_da_gupy(1)
    del sem_link["jobUrl"]
    gupy.vagas = [sem_link]

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.erro == "Uma vaga da Gupy veio sem o campo jobUrl.\n"


def test_nenhum_site_respondendo_termina_com_erro(gupy: GupyFalsa, roda: Roda) -> None:
    gupy.defeitos = {1: Defeito(codigo=403)}

    rodada = roda()

    assert rodada.codigo == 1
    assert rodada.saida == "A Gupy respondeu 0 de 1 buscas e trouxe 0 vagas.\n"
    assert rodada.erro == "Nenhum site respondeu. A Gupy respondeu com o erro 403.\n"

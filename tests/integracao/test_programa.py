import os
import subprocess
import sys
from pathlib import Path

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
    assert "erro de escrita na linha 1" in rodada.stderr

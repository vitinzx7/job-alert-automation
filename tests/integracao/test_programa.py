import subprocess
import sys


def test_programa_roda_e_termina_sem_erro() -> None:
    rodada = subprocess.run(
        [sys.executable, "-m", "job_alert"], capture_output=True, text=True, check=False
    )

    assert rodada.returncode == 0, rodada.stderr

"""Procura vagas de TI e avisa por uma issue do GitHub."""

import os
import sys
from pathlib import Path

from job_alert.configuracao import ErroDeConfiguracao, le_configuracao


def main() -> int:
    try:
        config = le_configuracao(Path("config.toml"), os.environ.get("CONFIG", ""))
    except ErroDeConfiguracao as erro:
        print(erro, file=sys.stderr)
        return 1
    if config.falta:
        print(f"Falta preencher na configuração: {', '.join(config.falta)}.")
        return 0

    print("A busca de vagas ainda não foi ligada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

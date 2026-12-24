"""Procura vagas de TI e avisa por uma issue do GitHub."""

import os
import sys
from pathlib import Path

from job_alert import gupy
from job_alert.configuracao import ErroDeConfiguracao, le_configuracao


def main(endereco: str = gupy.ENDERECO, ritmo: gupy.Ritmo = gupy.Ritmo()) -> int:
    try:
        return roda(endereco, ritmo)
    except (ErroDeConfiguracao, gupy.FormatoMudou) as erro:
        print(erro, file=sys.stderr)
        return 1


def roda(endereco: str, ritmo: gupy.Ritmo) -> int:
    config = le_configuracao(Path("config.toml"), os.environ.get("CONFIG", ""))
    if config.falta:
        print(f"Falta preencher na configuração: {', '.join(config.falta)}.")
        return 0

    vagas = gupy.busca(config, endereco, ritmo)
    # O registro da rodada é público, então só mostra contagens.
    print(f"A Gupy trouxe {len(vagas)} vagas em {config.buscas} buscas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

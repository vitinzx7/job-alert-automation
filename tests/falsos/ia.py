"""Entregas de mentira, no formato que o README pede para a IA."""

import json
from typing import Any

from tests.falsos.github import GitHubFalso


def vaga_da_ia(numero: int, **mudancas: Any) -> dict[str, Any]:
    vaga = {
        "titulo": "Estágio em Redes",
        "empresa": "Empresa",
        "lugar": "Campinas",
        "link": f"https://vagas.example/vaga/{numero}",
        "publicada": "2026-12-20",
        "prazo": None,
        "motivo": "Aceita ADS.",
        "alerta": None,
    }
    return vaga | mudancas


def entrega(github: GitHubFalso, dia_e_hora: str, *vagas: Any) -> None:
    guarda(github, dia_e_hora, json.dumps(vagas).encode())


def guarda(github: GitHubFalso, dia_e_hora: str, conteudo: bytes) -> None:
    github.branches.setdefault("ia", {})[f"ia/{dia_e_hora}.json"] = conteudo

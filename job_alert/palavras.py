"""Palavras que o filtro procura.

Escreva sem acento e em minúscula. O filtro só aceita a palavra inteira, e o espaço também vale
por hífen ou por nada: "nivel 1" acha "nivel-1" e "nivel1".
"""

import re
from collections.abc import Iterable

NIVEIS = {
    "estagio": (
        "estagio",
        "estagios",
        "estagiario",
        "estagiaria",
        "estagiarios",
        "estagiarias",
        "intern",
        "internship",
    ),
    "trainee": ("trainee", "trainees"),
    "junior": ("junior", "juniores", "jr", "n1", "nivel 1", "nivel i"),
}


def alguma_de(palavras: Iterable[str]) -> re.Pattern[str]:
    opcoes = "|".join(
        "[ -]?".join(re.escape(parte) for parte in palavra.split()) for palavra in palavras
    )
    # O \b não serve: ele trata o "_" como letra, e há título como "ESTAGIO_TI_2027".
    return re.compile(rf"(?<![a-z0-9])(?:{opcoes})(?![a-z0-9])")

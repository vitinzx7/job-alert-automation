"""Lembra as vagas que já foram enviadas, para nenhuma repetir.

Elas ficam no arquivo enviadas.txt da branch dados. Cada linha tem o site, o número da vaga e o
dia do envio, como em gupy-12345678;2026-12-23.
"""

import re
from base64 import b64decode
from collections.abc import Iterable
from dataclasses import dataclass

from job_alert.github import GitHub, NaoEncontrado
from job_alert.vaga import Vaga

BRANCH = "dados"
ARQUIVO = "enviadas.txt"
LINHA = re.compile(r"[^;\s]+;[0-9]{4}-[0-9]{2}-[0-9]{2}")


class ArquivoComDefeito(Exception):
    pass


@dataclass(frozen=True)
class Enviadas:
    linhas: tuple[str, ...] = ()
    versao: str = ""
    """Código que o GitHub dá a cada versão do arquivo. Fica vazio se ele não existe."""

    @property
    def chaves(self) -> frozenset[str]:
        return frozenset(linha.split(";")[0] for linha in self.linhas)


def le_enviadas(github: GitHub) -> Enviadas:
    try:
        arquivo = github.pede("GET", f"contents/{ARQUIVO}?ref={BRANCH}")
    except NaoEncontrado:
        return Enviadas()

    try:
        # Acima de 1 MB, o GitHub manda o arquivo sem o conteúdo e troca o "base64" por "none".
        if arquivo["encoding"] != "base64":
            raise ValueError
        texto = b64decode(arquivo["content"]).decode("ascii")
    except ValueError:
        raise ArquivoComDefeito(
            f"Não deu para ler o {ARQUIVO}. Corrija ou apague o arquivo na branch {BRANCH}."
        ) from None
    return Enviadas(le_linhas(texto), arquivo["sha"])


def le_linhas(texto: str) -> tuple[str, ...]:
    linhas = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        if not linha.strip():
            continue
        if not LINHA.fullmatch(linha.strip()):
            raise ArquivoComDefeito(
                f"A linha {numero} do {ARQUIVO} está com defeito. "
                f"Corrija ou apague essa linha na branch {BRANCH}."
            )
        linhas.append(linha.strip())
    return tuple(linhas)


def tira_repetidas(vagas: Iterable[Vaga], enviadas: Enviadas) -> list[Vaga]:
    chaves = enviadas.chaves
    return [vaga for vaga in vagas if vaga.chave not in chaves]

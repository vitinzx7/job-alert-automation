"""Lembra as vagas que já foram enviadas, para nenhuma repetir.

Elas ficam na branch dados: as da busca no enviadas.txt e as da IA no enviadas-ia.txt. Cada linha
tem o site, o número da vaga e o dia do envio, como em gupy-12345678;2026-12-23.
"""

import re
from base64 import b64decode, b64encode
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from job_alert.github import GitHub, NaoEncontrado
from job_alert.vaga import Vaga

BRANCH = "dados"
ARQUIVO = "enviadas.txt"
ARQUIVO_DA_IA = "enviadas-ia.txt"
LINHA = re.compile(r"[^;\s]+;[0-9]{4}-[0-9]{2}-[0-9]{2}")
EXPLICACAO = """# Vagas já enviadas

O robô anota aqui as vagas que já foram enviadas, para não repetir nenhuma.
Esta branch tem um histórico só dela e não entra na `main`.
"""


class ArquivoComDefeito(Exception):
    pass


@dataclass(frozen=True)
class Enviadas:
    linhas: tuple[str, ...] = ()
    versao: str = ""
    """Código que o GitHub dá a cada versão do arquivo. Fica vazio se ele não existe."""
    arquivo: str = ARQUIVO

    @property
    def chaves(self) -> frozenset[str]:
        return frozenset(linha.split(";")[0] for linha in self.linhas)


def le_enviadas(github: GitHub, nome: str = ARQUIVO) -> Enviadas:
    try:
        arquivo = github.pede("GET", f"contents/{nome}?ref={BRANCH}")
    except NaoEncontrado:
        _garante_a_branch(github)
        return Enviadas(arquivo=nome)

    try:
        # Acima de 1 MB, o GitHub manda o arquivo sem o conteúdo e troca o "base64" por "none".
        if arquivo["encoding"] != "base64":
            raise ValueError
        texto = b64decode(arquivo["content"]).decode("ascii")
    except ValueError:
        raise ArquivoComDefeito(
            f"Não deu para ler o {nome}. Corrija ou apague o arquivo na branch {BRANCH}."
        ) from None
    return Enviadas(le_linhas(texto, nome), arquivo["sha"], nome)


def _garante_a_branch(github: GitHub) -> None:
    """Cria a branch com um histórico separado, sem copiar nada da main.

    Isso acontece antes do aviso. Assim, a falta de permissão para gravar aparece já na primeira
    rodada, e não depois que as vagas foram enviadas.
    """
    try:
        github.pede("GET", f"git/ref/heads/{BRANCH}")
    except NaoEncontrado:
        leia_me = {"path": "README.md", "mode": "100644", "type": "blob", "content": EXPLICACAO}
        arvore = github.pede("POST", "git/trees", {"tree": [leia_me]})
        commit = github.pede(
            "POST",
            "git/commits",
            {"message": f"docs: explica a branch {BRANCH}", "tree": arvore["sha"], "parents": []},
        )
        github.pede("POST", "git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": commit["sha"]})


def le_linhas(texto: str, nome: str = ARQUIVO) -> tuple[str, ...]:
    linhas = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        if not linha.strip():
            continue
        if not LINHA.fullmatch(linha.strip()):
            raise ArquivoComDefeito(
                f"A linha {numero} do {nome} está com defeito. "
                f"Corrija ou apague essa linha na branch {BRANCH}."
            )
        linhas.append(linha.strip())
    return tuple(linhas)


def tira_repetidas(vagas: Iterable[Vaga], ja_foram: Collection[str]) -> list[Vaga]:
    return [vaga for vaga in vagas if vaga.chave not in ja_foram]


def salva_enviadas(github: GitHub, antes: Enviadas, chaves: Sequence[str], dia: date) -> None:
    """Acrescenta as vagas no fim do arquivo que foi lido no começo da rodada."""
    if not chaves:
        return

    linhas = [*antes.linhas, *(f"{chave};{dia.isoformat()}" for chave in chaves)]
    conteudo = "".join(f"{linha}\n" for linha in linhas)
    dados = {
        "message": f"Vagas enviadas: {len(chaves)}",
        "content": b64encode(conteudo.encode()).decode(),
        "branch": BRANCH,
    }
    if antes.versao:
        # Se o arquivo mudou depois da leitura, o GitHub recusa a troca em vez de apagar a mudança.
        dados["sha"] = antes.versao
    github.pede("PUT", f"contents/{antes.arquivo}", dados)

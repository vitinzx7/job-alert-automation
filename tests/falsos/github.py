"""GitHub de mentira, para os testes não mexerem em repositório nenhum.

Segue a documentação da API e as respostas que o GitHub deu em 24/12/2026.
"""

import json
from base64 import b64decode, b64encode
from hashlib import sha1
from http.server import BaseHTTPRequestHandler
from itertools import count
from textwrap import wrap
from typing import Any
from urllib.parse import parse_qsl

from tests.falsos.site import SiteFalso

Resposta = tuple[int, dict[str, Any]]


class GitHubFalso(SiteFalso):
    repositorio = "pessoa/vagas"
    token = "token-de-mentira"

    def __init__(self) -> None:
        super().__init__()
        self.branches: dict[str, dict[str, bytes]] = {"main": {"README.md": b"# Vagas\n"}}
        """Os arquivos de cada branch."""
        self.issues: list[dict[str, Any]] = []
        self.pedidos: list[tuple[str, dict[str, Any]]] = []
        """Cada pedido e os dados dele, como em ("PUT contents/enviadas.txt", {...})."""
        self.defeitos: dict[str, int] = {}
        """Código de erro para um pedido, como em {"PUT contents/enviadas.txt": 500}."""
        self._arvores: dict[str, dict[str, bytes]] = {}
        self._commits: dict[str, dict[str, bytes]] = {}
        self._codigos = (f"{numero:040x}" for numero in count(1))

    def _atende(self, conexao: BaseHTTPRequestHandler) -> None:
        caminho, _, consulta = conexao.path.partition("?")
        caminho = caminho.removeprefix(f"/repos/{self.repositorio}/")
        corpo = conexao.rfile.read(int(conexao.headers.get("Content-Length", 0)))
        dados = json.loads(corpo) if corpo else dict(parse_qsl(consulta))
        pedido = f"{conexao.command} {caminho}"
        self.pedidos.append((pedido, dados))

        if conexao.headers.get("Authorization") != f"Bearer {self.token}":
            codigo, resposta = _erro(401, "Bad credentials")
        elif pedido in self.defeitos:
            codigo, resposta = _erro(self.defeitos[pedido], "Defeito do teste")
        else:
            codigo, resposta = self._executa(conexao.command, caminho, dados)

        conexao.send_response(codigo)
        conexao.end_headers()
        conexao.wfile.write(json.dumps(resposta).encode())

    def _executa(self, metodo: str, caminho: str, dados: dict[str, Any]) -> Resposta:
        match metodo, *caminho.split("/"):
            case "GET", "contents", arquivo:
                return self._le(arquivo, dados["ref"])
            case "PUT", "contents", arquivo:
                return self._grava(arquivo, dados)
            case "GET", "git", "trees", onde:
                return self._lista(*onde.split(":"))
            case "GET", "git", "blobs", codigo:
                return self._le_pela_versao(codigo)
            case "GET", "git", "ref", "heads", branch if branch in self.branches:
                return 200, {"ref": f"refs/heads/{branch}"}
            case "POST", "git", "trees":
                codigo = next(self._codigos)
                self._arvores[codigo] = {
                    item["path"]: item["content"].encode() for item in dados["tree"]
                }
                return 201, {"sha": codigo}
            case "POST", "git", "commits" if dados["tree"] in self._arvores:
                codigo = next(self._codigos)
                self._commits[codigo] = self._arvores[dados["tree"]]
                return 201, {"sha": codigo}
            case "POST", "git", "refs":
                return self._cria_branch(dados["ref"].removeprefix("refs/heads/"), dados["sha"])
            case "POST", "issues":
                if len(dados["body"]) > 65_536:
                    return _erro(422, "body is too long (maximum is 65536 characters)")
                self.issues.append(dados)
                return 201, {"number": len(self.issues)}
        return _erro(404, "Not Found")

    def _le(self, arquivo: str, branch: str) -> Resposta:
        if branch not in self.branches:
            return _erro(404, f"No commit found for the ref {branch}")
        if arquivo not in self.branches[branch]:
            return _erro(404, "Not Found")

        conteudo = self.branches[branch][arquivo]
        grande = len(conteudo) > 1_000_000
        linhas = wrap(b64encode(conteudo).decode(), 60)
        return 200, {
            "type": "file",
            "encoding": "none" if grande else "base64",
            "size": len(conteudo),
            "content": "" if grande else "".join(f"{linha}\n" for linha in linhas),
            "sha": versao(conteudo),
        }

    def _lista(self, branch: str, pasta: str) -> Resposta:
        arquivos = [
            {"path": caminho.removeprefix(f"{pasta}/"), "type": "blob", "sha": versao(conteudo)}
            | {"size": len(conteudo)}
            for caminho, conteudo in self.branches.get(branch, {}).items()
            if caminho.startswith(f"{pasta}/")
        ]
        return (200, {"tree": arquivos}) if arquivos else _erro(404, "Not Found")

    def _le_pela_versao(self, codigo: str) -> Resposta:
        for arquivos in self.branches.values():
            for conteudo in arquivos.values():
                if versao(conteudo) == codigo:
                    linhas = wrap(b64encode(conteudo).decode(), 60)
                    return 200, {"encoding": "base64", "content": "".join(f"{x}\n" for x in linhas)}
        return _erro(404, "Not Found")

    def _grava(self, arquivo: str, dados: dict[str, Any]) -> Resposta:
        branch = dados["branch"]
        if branch not in self.branches:
            return _erro(404, f"Branch {branch} not found")

        atual = self.branches[branch].get(arquivo)
        if atual is not None and "sha" not in dados:
            return _erro(422, '"sha" wasn\'t supplied.')
        if "sha" in dados and (atual is None or dados["sha"] != versao(atual)):
            return _erro(409, f"{arquivo} does not match {dados['sha']}")

        self.branches[branch][arquivo] = b64decode(dados["content"], validate=True)
        return 201 if atual is None else 200, {"commit": {"message": dados["message"]}}

    def _cria_branch(self, branch: str, commit: str) -> Resposta:
        if branch in self.branches:
            return _erro(422, "Reference already exists")
        if commit not in self._commits:
            return _erro(422, "Object does not exist")
        self.branches[branch] = dict(self._commits[commit])
        return 201, {"ref": f"refs/heads/{branch}"}


def versao(conteudo: bytes) -> str:
    """Calcula o código da versão do mesmo jeito que o Git."""
    return sha1(b"blob %d\0" % len(conteudo) + conteudo).hexdigest()


def _erro(codigo: int, mensagem: str) -> Resposta:
    return codigo, {"message": mensagem, "status": str(codigo)}

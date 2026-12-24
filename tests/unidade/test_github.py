import time
from http.server import BaseHTTPRequestHandler
from typing import Any

import pytest

from job_alert import github as api
from job_alert.github import ErroDoGitHub, GitHub, NaoEncontrado, conecta
from tests.falsos.github import GitHubFalso
from tests.falsos.site import SiteFalso


class SiteQueAnota(SiteFalso):
    """Responde sempre a mesma coisa e anota os cabeçalhos que recebeu."""

    def __init__(
        self, corpo: str = "{}", codigo: int = 200, demora: float = 0, **cabecalhos: str
    ) -> None:
        super().__init__()
        self.corpo, self.codigo, self.demora, self.cabecalhos = corpo, codigo, demora, cabecalhos
        self.recebidos: list[dict[str, str]] = []

    def _atende(self, conexao: BaseHTTPRequestHandler) -> None:
        self.recebidos.append(dict(conexao.headers))
        time.sleep(self.demora)
        conexao.send_response(self.codigo)
        for nome, valor in self.cabecalhos.items():
            conexao.send_header(nome.replace("_", "-"), valor)
        conexao.end_headers()
        conexao.wfile.write(self.corpo.encode())


def test_se_identifica_e_manda_os_dados() -> None:
    with SiteQueAnota(corpo='{"number": 1}') as site:
        resposta = GitHub(site.endereco, "pessoa/vagas", "segredo").pede("POST", "issues", {})

    assert resposta == {"number": 1}
    assert site.recebidos[0]["Authorization"] == "Bearer segredo"
    assert site.recebidos[0]["Content-Type"] == "application/json"
    assert site.recebidos[0]["X-Github-Api-Version"] == "2026-03-10"


@pytest.mark.parametrize("metodo", ["GET", "POST"])
def test_nao_leva_o_token_para_outro_endereco(metodo: str) -> None:
    with (
        SiteQueAnota() as outro,
        SiteQueAnota(codigo=302, Location=outro.endereco) as site,
        pytest.raises(ErroDoGitHub, match=f"erro 302 ao pedido {metodo} issues"),
    ):
        GitHub(site.endereco, "pessoa/vagas", "segredo").pede(metodo, "issues")

    assert outro.recebidos == []


def test_erro_diz_o_codigo_e_o_pedido(github: GitHubFalso) -> None:
    github.defeitos = {"PUT contents/enviadas.txt": 403}

    with pytest.raises(ErroDoGitHub) as erro:
        conecta().pede("PUT", "contents/enviadas.txt", {})

    assert str(erro.value) == (
        "O GitHub respondeu com o erro 403 ao pedido PUT contents/enviadas.txt."
    )


def test_separa_o_que_nao_existe_dos_outros_erros(github: GitHubFalso) -> None:
    with pytest.raises(NaoEncontrado):
        conecta().pede("GET", "contents/enviadas.txt?ref=dados")


@pytest.mark.parametrize(
    "defeito",
    [{"corpo": "<html>"}, {"Content_Length": "100"}, {"demora": 1}],
    ids=["pagina-html", "cortada-no-meio", "demora"],
)
def test_resposta_que_nao_serve(defeito: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "ESPERA", 0.3)

    with (
        SiteQueAnota(**defeito) as site,
        pytest.raises(ErroDoGitHub, match="não deu uma resposta válida ao pedido GET issues"),
    ):
        GitHub(site.endereco, "pessoa/vagas", "segredo").pede("GET", "issues")


def test_github_fora_do_ar() -> None:
    with SiteQueAnota() as desligado:
        endereco = desligado.endereco

    with pytest.raises(ErroDoGitHub, match="não deu uma resposta válida ao pedido GET issues"):
        GitHub(endereco, "pessoa/vagas", "segredo").pede("GET", "issues")


def test_diz_o_que_falta_fora_do_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_API_URL", "https://api.github.com")
    monkeypatch.setenv("GITHUB_TOKEN", "")
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)

    with pytest.raises(ErroDoGitHub, match="entrega: GITHUB_REPOSITORY, GITHUB_TOKEN"):
        conecta()


def test_token_nao_aparece_quando_o_objeto_e_mostrado(github: GitHubFalso) -> None:
    assert github.token not in repr(conecta())

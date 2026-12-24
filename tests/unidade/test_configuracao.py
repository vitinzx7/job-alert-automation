from pathlib import Path

import pytest

from job_alert.configuracao import Configuracao, ErroDeConfiguracao, interpreta, le_configuracao

RAIZ = Path(__file__).parents[2]

COMPLETA = """
palavras = ["suporte", " estágio "]
estado = "SP"
remoto = true
niveis = ["Estágio", "júnior"]
"""


def test_le_todos_os_campos() -> None:
    assert interpreta(COMPLETA) == Configuracao(
        palavras=("suporte", "estágio"),
        estado="São Paulo",
        remoto=True,
        niveis=("estagio", "junior"),
    )


@pytest.mark.parametrize("escrito", ["SP", "sp", "São Paulo", " são paulo "])
def test_aceita_o_estado_por_sigla_ou_nome(escrito: str) -> None:
    assert interpreta(f'estado = "{escrito}"').estado == "São Paulo"


def test_estado_sem_acento_vira_o_nome_que_a_gupy_usa() -> None:
    assert interpreta('estado = "sao paulo"').estado == "São Paulo"


def test_configuracao_vazia_diz_o_que_falta() -> None:
    vazia = interpreta('palavras = [""]\nestado = ""\nremoto = false\nniveis = []')

    assert vazia.falta == ("palavras", "estado ou remoto", "niveis")


def test_vaga_remota_dispensa_o_estado() -> None:
    config = interpreta('palavras = ["ti"]\nremoto = true\nniveis = ["junior"]')

    assert config.falta == ()


def test_arquivo_do_repositorio_pode_ser_lido() -> None:
    le_configuracao(RAIZ / "config.toml")


def test_arquivo_salvo_pelo_bloco_de_notas_do_windows_pode_ser_lido(tmp_path: Path) -> None:
    arquivo = tmp_path / "config.toml"
    arquivo.write_text(COMPLETA, encoding="utf-8-sig")

    assert le_configuracao(arquivo) == interpreta(COMPLETA)


def test_arquivo_em_outra_codificacao_para_com_erro(tmp_path: Path) -> None:
    arquivo = tmp_path / "config.toml"
    arquivo.write_text(COMPLETA, encoding="latin-1")

    with pytest.raises(ErroDeConfiguracao, match=r"Salve o arquivo config\.toml em UTF-8"):
        le_configuracao(arquivo)


def test_configuracao_secreta_vale_no_lugar_do_arquivo(tmp_path: Path) -> None:
    arquivo = tmp_path / "config.toml"
    arquivo.write_text('palavras = ["do arquivo"]', encoding="utf-8")

    assert le_configuracao(arquivo, 'palavras = ["do secret"]').palavras == ("do secret",)
    assert le_configuracao(arquivo, "").palavras == ("do arquivo",)


def test_arquivo_que_nao_existe_para_com_erro(tmp_path: Path) -> None:
    with pytest.raises(ErroDeConfiguracao, match=r"Não achei o arquivo config\.toml"):
        le_configuracao(tmp_path / "config.toml")


def test_erro_de_escrita_diz_a_linha() -> None:
    with pytest.raises(ErroDeConfiguracao, match="erro de escrita na linha 2"):
        interpreta('estado = "SP"\npalavras = [suporte]')


@pytest.mark.parametrize(
    ("texto", "mensagem"),
    [
        ('palavras = "segredo"', "Não entendi o campo palavras"),
        ("palavras = [1]", "Não entendi o campo palavras"),
        ('estado = "segredo"', "Não entendi o campo estado"),
        ("estado = 61", "Não entendi o campo estado"),
        ('remoto = "segredo"', "Não entendi o campo remoto"),
        ('niveis = ["segredo"]', "nível desconhecido"),
        ("segredo = true", "campo desconhecido"),
        ("palavras = [segredo]", "erro de escrita"),
        ('palavras = ["segredo', "erro de escrita"),
    ],
)
def test_erro_explica_sem_repetir_o_que_foi_escrito(texto: str, mensagem: str) -> None:
    with pytest.raises(ErroDeConfiguracao, match=mensagem) as erro:
        interpreta(texto)

    assert "segredo" not in str(erro.value)


def test_recusa_mais_buscas_do_que_cabem_na_rodada() -> None:
    palavras = [f"palavra {numero}" for numero in range(11)]

    assert interpreta(f'palavras = {palavras}\nestado = "SP"').buscas == 11
    with pytest.raises(ErroDeConfiguracao, match="22 buscas por rodada, e o limite é 20"):
        interpreta(f'palavras = {palavras}\nestado = "SP"\nremoto = true')

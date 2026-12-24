from dataclasses import replace

from job_alert.vaga import Vaga, limpa_vaga

VAGA = Vaga(
    site="gupy",
    numero="12345678",
    titulo="Está\u200bgio em <b>Redes</b>",
    empresa="Empresa\u200b Exemplo",
    estado="São Paulo",
    remota=False,
    publicada=None,
    descricao="Cursando Ciência da Compu\u00adtação.",
    link="https://exemplo.gupy.io/jobs/12345678",
)


def test_chave_junta_o_site_e_o_numero() -> None:
    assert VAGA.chave == "gupy-12345678"


def test_limpa_o_titulo_a_empresa_e_a_descricao() -> None:
    limpa = limpa_vaga(VAGA)

    assert limpa.titulo == "Estágio em Redes"
    assert limpa.empresa == "Empresa Exemplo"
    assert limpa.descricao == "Cursando Ciência da Computação."
    assert limpa.link == VAGA.link


def test_marca_so_a_vaga_que_esconde_texto_no_titulo() -> None:
    assert limpa_vaga(VAGA).marcas == ("texto escondido no título",)
    assert limpa_vaga(replace(VAGA, titulo="Estágio em Redes")).marcas == ()

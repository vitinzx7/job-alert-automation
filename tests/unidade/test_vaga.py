from job_alert.vaga import Vaga


def test_chave_junta_o_site_e_o_numero() -> None:
    vaga = Vaga(
        site="gupy",
        numero="12345678",
        titulo="Estágio em Infraestrutura de TI",
        empresa="Empresa Exemplo",
        estado="São Paulo",
        remota=False,
        publicada=None,
        descricao="",
        link="https://exemplo.gupy.io/jobs/12345678",
    )

    assert vaga.chave == "gupy-12345678"

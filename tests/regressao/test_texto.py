from job_alert.texto import desarma


def test_empresa_com_endereco_no_nome_continua_legivel() -> None:
    """Em 25/12/2026, uma vaga da Gupy chegou com a empresa "(link removido)"."""
    assert desarma("www.empresa.example") == "`www[.]empresa[.]example`"

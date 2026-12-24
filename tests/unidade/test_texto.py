from job_alert.texto import simplifica


def test_simplifica_tira_acento_maiuscula_e_espaco_sobrando() -> None:
    assert simplifica("  Estágio   JÚNIOR ") == "estagio junior"

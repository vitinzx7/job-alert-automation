"""Escolhe as vagas que combinam com a configuração."""

from collections.abc import Iterable
from datetime import datetime, timedelta

from job_alert.configuracao import Configuracao
from job_alert.palavras import NIVEIS, alguma_de
from job_alert.texto import simplifica
from job_alert.vaga import Vaga

IDADE_MAXIMA = timedelta(days=60)


def filtra(vagas: Iterable[Vaga], config: Configuracao, agora: datetime) -> list[Vaga]:
    nivel = alguma_de(palavra for nome in config.niveis for palavra in NIVEIS[nome])
    return [
        vaga
        for vaga in vagas
        if nivel.search(simplifica(vaga.titulo))
        and _no_lugar(vaga, config)
        and _recente(vaga, agora)
    ]


def _no_lugar(vaga: Vaga, config: Configuracao) -> bool:
    no_estado = bool(config.estado) and simplifica(vaga.estado) == simplifica(config.estado)
    return no_estado or (config.remoto and vaga.remota)


def _recente(vaga: Vaga, agora: datetime) -> bool:
    return vaga.publicada is None or agora - vaga.publicada <= IDADE_MAXIMA

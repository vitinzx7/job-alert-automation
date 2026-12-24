"""Escolhe as vagas que combinam com a configuração e marca as que deixam dúvida."""

import re
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime, timedelta

from job_alert.configuracao import Configuracao
from job_alert.palavras import CURSOS_DE_TI, NIVEIS, OUTRA_AREA, TI, alguma_de
from job_alert.texto import simplifica
from job_alert.vaga import Vaga

IDADE_MAXIMA = timedelta(days=60)
ALGUM_NIVEL = alguma_de(palavra for nivel in NIVEIS.values() for palavra in nivel)
ALGUMA_OUTRA_AREA = alguma_de(OUTRA_AREA)
ALGUM_CURSO_DE_TI = alguma_de(CURSOS_DE_TI)


def filtra(vagas: Iterable[Vaga], config: Configuracao, agora: datetime) -> list[Vaga]:
    nivel = alguma_de(palavra for nome in config.niveis for palavra in NIVEIS[nome])
    area = alguma_de([*TI, *_areas_pedidas(config)])
    escolhidas = []

    for vaga in vagas:
        titulo = simplifica(vaga.titulo)
        if not (nivel.search(titulo) and _no_lugar(vaga, config) and _recente(vaga, agora)):
            continue

        marcas = [*vaga.marcas]
        if not area.search(ALGUMA_OUTRA_AREA.sub(" ", titulo)):
            if not _cita_curso_de_ti(vaga.descricao):
                continue
            marcas.append("confira se é de TI")
        if vaga.publicada is None:
            marcas.append("sem data")
        escolhidas.append(replace(vaga, marcas=tuple(marcas)))

    return escolhidas


def _areas_pedidas(config: Configuracao) -> list[str]:
    """A palavra que a pessoa pediu vale como área, menos nível: "estagio" serve para todas."""
    pedidas = map(simplifica, config.palavras)
    return [palavra for palavra in pedidas if not ALGUM_NIVEL.search(palavra)]


def _no_lugar(vaga: Vaga, config: Configuracao) -> bool:
    no_estado = bool(config.estado) and simplifica(vaga.estado) == simplifica(config.estado)
    return no_estado or (config.remoto and vaga.remota)


def _recente(vaga: Vaga, agora: datetime) -> bool:
    return vaga.publicada is None or agora - vaga.publicada <= IDADE_MAXIMA


def _cita_curso_de_ti(descricao: str) -> bool:
    # ADS só em maiúscula, para não confundir com "Google Ads".
    ads = re.search(r"\bADS\b", descricao)
    return bool(ads or ALGUM_CURSO_DE_TI.search(simplifica(descricao)))

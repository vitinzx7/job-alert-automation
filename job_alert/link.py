"""Confere se o link da vaga abre mesmo o site de onde ela veio."""

import re
from dataclasses import replace

from job_alert.vaga import Vaga

DOMINIOS = {"gupy": "gupy.io"}
MAIOR_LINK = 500


def confere_link(vaga: Vaga) -> Vaga:
    if link_do_site(vaga.link, DOMINIOS[vaga.site]):
        return vaga
    return replace(vaga, link="", marcas=(*vaga.marcas, "link suspeito removido"))


def link_do_site(link: str, dominio: str) -> bool:
    """Aceita só https, o domínio ou um subdomínio dele, e os caracteres comuns de um endereço.

    A lista diz o que pode entrar, e não o que é proibido. Em https://golpe.example\\@gupy.io, o
    urlsplit do Python lê gupy.io, mas o navegador abre golpe.example. Aqui a barra invertida e o
    @ não passam.
    """
    aceito = rf"https://(?:[a-z0-9-]+\.)*{re.escape(dominio)}(?:/[A-Za-z0-9/?&=%+._~-]*)?"
    return len(link) <= MAIOR_LINK and re.fullmatch(aceito, link) is not None

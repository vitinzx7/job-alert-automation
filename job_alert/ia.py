"""Lê as vagas que uma IA deixou na branch ia.

Essa parte é opcional. Cada arquivo da pasta ia é uma entrega, no formato que o README mostra.
"""

import binascii
import json
import re
from base64 import b64decode
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Any

from job_alert.aviso import BRASILIA
from job_alert.github import GitHub, NaoEncontrado
from job_alert.link import DOMINIOS, link_do_site
from job_alert.vaga import Vaga, limpa_vaga

BRANCH = "ia"
PASTA = "ia"
NOME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{4})\.json")
MAXIMO_DE_ENTREGAS = 10
MAIOR_ENTREGA = 100_000  # Em bytes.
# Códigos que só dizem de onde veio a visita. O mesmo anúncio aparece com e sem eles.
RASTREIO = re.compile(r"(?:utm_[a-z]+|gclid|fbclid|jobBoardSource)=")


@dataclass(frozen=True)
class Entregas:
    lidas: int = 0
    vagas: tuple[Vaga, ...] = ()
    com_defeito: tuple[str, ...] = ()
    """Data e hora de cada entrega que não deu para ler, como em 2026-12-26-1415."""


def le_entregas(github: GitHub) -> Entregas:
    """Lê as entregas mais novas. A que já foi avisada é barrada depois, vaga por vaga."""
    try:
        pasta = github.pede("GET", f"git/trees/{BRANCH}:{PASTA}")
    except NaoEncontrado:
        return Entregas()

    arquivos = {nome[1]: item for item in pasta["tree"] if (nome := NOME.fullmatch(item["path"]))}
    vagas: dict[str, Vaga] = {}
    com_defeito = []
    novas = sorted(arquivos)[-MAXIMO_DE_ENTREGAS:]
    for dia_e_hora in novas:
        try:
            if arquivos[dia_e_hora].get("size", 0) > MAIOR_ENTREGA:
                raise ValueError
            arquivo = github.pede("GET", f"git/blobs/{arquivos[dia_e_hora]['sha']}")
            lidas = le_entrega(b64decode(arquivo["content"]).decode("utf-8-sig"))
        except (ValueError, RecursionError):  # O RecursionError vem de lista dentro de lista.
            com_defeito.append(dia_e_hora)
            continue
        for vaga in lidas:
            vagas.setdefault(vaga.chave, vaga)
    return Entregas(len(novas), tuple(vagas.values()), tuple(com_defeito))


def le_entrega(texto: str) -> list[Vaga]:
    entrega = json.loads(texto)
    if not isinstance(entrega, list):
        raise ValueError
    return [limpa_vaga(_le_vaga(item)) for item in entrega]


def _le_vaga(item: Any) -> Vaga:
    if not isinstance(item, dict):
        raise ValueError
    link = _texto(item, "link", obrigatorio=True).strip()
    numero = numero_da_gupy(link)
    publicada = _data(item, "publicada")
    prazo = _data(item, "prazo")
    return Vaga(
        site="gupy" if numero else "ia",
        numero=numero or codigo_do_link(link),
        titulo=_texto(item, "titulo", obrigatorio=True),
        empresa=_texto(item, "empresa", obrigatorio=True),
        estado=_texto(item, "lugar"),
        remota=False,
        publicada=publicada,
        descricao="",
        link=link,
        prazo=prazo.date() if prazo else None,
        motivo=_texto(item, "motivo"),
        alerta=_texto(item, "alerta"),
    )


def numero_da_gupy(link: str) -> str:
    """Acha o número da vaga, para a mesma vaga não chegar pela Gupy e pela IA.

    A Gupy escreve o link de dois jeitos: com o número à mostra ou dentro de um JSON em base64.
    """
    if not link_do_site(link, DOMINIOS["gupy"]):
        return ""
    if numero := re.search(r"/jobs?/([0-9]+)", link):
        return numero[1]
    if codigo := re.search(r"/job/(eyJ[A-Za-z0-9_-]+)", link):
        try:
            dados = json.loads(b64decode(codigo[1] + "==", altchars=b"-_"))
            return str(int(dados["jobId"]))
        except (binascii.Error, ValueError, KeyError, TypeError):
            return ""
    return ""


def codigo_do_link(link: str) -> str:
    """Resume o link num código curto, que serve de número para a vaga de qualquer site."""
    endereco, _, consulta = link.partition("?")
    parametros = "&".join(p for p in consulta.split("&") if not RASTREIO.match(p))
    # O mesmo site pode atender em www e em www2.
    limpo = re.sub(r"^https://www\d*\.", "https://", f"{endereco.rstrip('/')}?{parametros}".lower())
    return sha256(limpo.encode()).hexdigest()[:16]


def _texto(item: dict[str, Any], campo: str, obrigatorio: bool = False) -> str:
    valor = item.get(campo)
    if valor is None and not obrigatorio:
        return ""
    if not isinstance(valor, str) or (obrigatorio and not valor.strip()):
        raise ValueError
    return valor


def _data(item: dict[str, Any], campo: str) -> datetime | None:
    """Data que não deu para ler some do aviso, mas não derruba a vaga."""
    try:
        return datetime.strptime(_texto(item, campo).strip(), "%Y-%m-%d").replace(tzinfo=BRASILIA)
    except ValueError:
        return None

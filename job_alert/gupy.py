"""Busca vagas na Gupy.

A API da Gupy não é documentada. Os campos e os filtros usados aqui foram conferidos em
23/12/2026. Se um campo sumir, a busca para com erro, em vez de seguir sem ele.
"""

import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from job_alert.configuracao import Configuracao
from job_alert.vaga import Vaga

ENDERECO = "https://portal.gupy.io/api/job-search/jobs"
CABECALHOS = {"Accept": "application/json", "User-Agent": "job-alert-automation"}
CAMPOS = ("id", "name", "careerPageName", "state", "publishedDate", "description", "jobUrl")


class FormatoMudou(Exception):
    pass


@dataclass(frozen=True)
class Ritmo:
    """Tempos da busca, em segundos."""

    pausa: float = 2
    espera: float = 10


def busca(
    config: Configuracao, endereco: str = ENDERECO, ritmo: Ritmo = Ritmo()
) -> tuple[Vaga, ...]:
    vagas: dict[str, Vaga] = {}
    for posicao, filtro in enumerate(monta_filtros(config)):
        if posicao:
            time.sleep(ritmo.pausa)
        for vaga in le_vagas(_pede(endereco, filtro, ritmo.espera), filtro):
            vagas.setdefault(vaga.chave, vaga)
    return tuple(vagas.values())


def monta_filtros(config: Configuracao) -> list[dict[str, str]]:
    """Separa estado e remoto, porque a vaga remota costuma vir sem estado."""
    lugares = []
    if config.estado:
        lugares.append({"state": config.estado})
    if config.remoto:
        lugares.append({"workplaceType": "remote"})
    return [{"jobName": palavra, **lugar} for lugar in lugares for palavra in config.palavras]


def _pede(endereco: str, filtro: dict[str, str], espera: float) -> Any:
    consulta = urlencode({**filtro, "limit": 50, "offset": 0})
    with urlopen(Request(f"{endereco}?{consulta}", headers=CABECALHOS), timeout=espera) as resposta:
        return json.load(resposta)


def le_vagas(resposta: Any, filtro: dict[str, str]) -> list[Vaga]:
    if not isinstance(resposta, dict) or not isinstance(resposta.get("data"), list):
        raise FormatoMudou("A resposta da Gupy veio sem a lista de vagas.")

    # Algumas vagas vêm sem workplaceType. Isso só atrapalha quando o filtro depende dele.
    campos = CAMPOS + (("workplaceType",) if "workplaceType" in filtro else ())
    return [_le_vaga(vaga, campos) for vaga in resposta["data"]]


def _le_vaga(vaga: Any, campos: tuple[str, ...]) -> Vaga:
    if not isinstance(vaga, dict):
        raise FormatoMudou("A lista da Gupy trouxe algo que não é uma vaga.")
    for campo in campos:
        if campo not in vaga:
            raise FormatoMudou(f"Uma vaga da Gupy veio sem o campo {campo}.")
    if not isinstance(vaga["id"], int):
        raise FormatoMudou("O campo id da Gupy não é mais um número.")

    return Vaga(
        site="gupy",
        numero=str(vaga["id"]),
        titulo=_texto(vaga, "name"),
        empresa=_texto(vaga, "careerPageName"),
        estado=_texto(vaga, "state"),
        remota=vaga.get("workplaceType") == "remote",
        publicada=_data(vaga),
        descricao=_texto(vaga, "description"),
        link=_texto(vaga, "jobUrl"),
    )


def _texto(vaga: dict[str, Any], campo: str) -> str:
    valor = vaga[campo]
    if valor is None:
        return ""
    if not isinstance(valor, str):
        raise FormatoMudou(f"O campo {campo} da Gupy não é mais um texto.")
    return valor


def _data(vaga: dict[str, Any]) -> datetime | None:
    escrita = _texto(vaga, "publishedDate")
    if not escrita:
        return None
    try:
        data = datetime.fromisoformat(escrita)
    except ValueError:
        raise FormatoMudou("O campo publishedDate da Gupy mudou de formato.") from None
    return data if data.tzinfo else data.replace(tzinfo=UTC)

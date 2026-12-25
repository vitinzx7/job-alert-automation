"""Busca vagas na Gupy.

A API da Gupy não é documentada. Os campos e os filtros usados aqui foram conferidos em
23/12/2026. Se um campo sumir, a busca para com erro, em vez de seguir sem ele.
"""

import json
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from job_alert.configuracao import Configuracao
from job_alert.vaga import Vaga

ENDERECO = "https://portal.gupy.io/api/job-search/jobs"
CABECALHOS = {"Accept": "application/json", "User-Agent": "job-alert-automation"}
CAMPOS = ("id", "name", "careerPageName", "state", "publishedDate", "description", "jobUrl")
MAIOR_RESPOSTA = 5_000_000  # Em bytes.


class FormatoMudou(Exception):
    pass


@dataclass(frozen=True)
class Ritmo:
    """Tempos da busca, em segundos."""

    pausa: float = 2
    espera: float = 10
    prazo: float = 80


@dataclass(frozen=True)
class Resultado:
    vagas: tuple[Vaga, ...]
    respostas: int
    problemas: tuple[str, ...]


def busca(config: Configuracao, endereco: str = ENDERECO, ritmo: Ritmo = Ritmo()) -> Resultado:
    vagas: dict[str, Vaga] = {}
    problemas: list[str] = []
    respostas = 0
    fim = time.monotonic() + ritmo.prazo

    for posicao, filtro in enumerate(monta_filtros(config)):
        if posicao:
            time.sleep(ritmo.pausa)
        if time.monotonic() + ritmo.espera > fim:
            problemas.append("A busca na Gupy demorou demais e parou antes do fim.")
            break

        try:
            resposta = _pede(endereco, filtro, ritmo.espera)
        except HTTPError as erro:
            erro.close()
            problemas.append(f"A Gupy respondeu com o erro {erro.code}.")
            if erro.code in (403, 429):  # Bloqueio ou limite: insistir só piora.
                break
            continue
        except (OSError, HTTPException):
            problemas.append("A Gupy não respondeu.")
            continue
        except ValueError:
            problemas.append("A Gupy mandou uma resposta que não deu para ler.")
            continue

        respostas += 1
        lidas = le_vagas(resposta, filtro)
        if not all(_combina(vaga, filtro) for vaga in lidas):
            # A Gupy ignora filtro que não conhece, em vez de responder com erro.
            problemas.append("A Gupy trouxe vagas fora do filtro, então podem faltar vagas.")
        for vaga in lidas:
            vagas.setdefault(vaga.chave, vaga)

    return Resultado(tuple(vagas.values()), respostas, tuple(dict.fromkeys(problemas)))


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
    pedido = Request(f"{endereco}?{consulta}", headers=CABECALHOS)
    fim = time.monotonic() + espera
    corpo = b""
    with urlopen(pedido, timeout=espera) as resposta:
        # O timeout vale para cada leitura, e não para a resposta inteira. Sem esta conta, um
        # site que manda um byte por vez prenderia a busca.
        while parte := resposta.read1(65536):
            corpo += parte
            if time.monotonic() > fim:
                raise TimeoutError
            if len(corpo) > MAIOR_RESPOSTA:
                raise ValueError
    return json.loads(corpo)


def _combina(vaga: Vaga, filtro: dict[str, str]) -> bool:
    return vaga.remota if "workplaceType" in filtro else vaga.estado == filtro["state"]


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
        publicada=_data(vaga, "publishedDate"),
        descricao=_texto(vaga, "description"),
        link=_texto(vaga, "jobUrl"),
        prazo=_prazo(vaga),
    )


def _texto(vaga: dict[str, Any], campo: str) -> str:
    valor = vaga[campo]
    if valor is None:
        return ""
    if not isinstance(valor, str):
        raise FormatoMudou(f"O campo {campo} da Gupy não é mais um texto.")
    return valor


def _data(vaga: dict[str, Any], campo: str) -> datetime | None:
    escrita = _texto(vaga, campo)
    if not escrita:
        return None
    try:
        data = datetime.fromisoformat(escrita)
    except ValueError:
        raise FormatoMudou(f"O campo {campo} da Gupy mudou de formato.") from None
    return data if data.tzinfo else data.replace(tzinfo=UTC)


def _prazo(vaga: dict[str, Any]) -> date | None:
    """O prazo é opcional, e a Gupy escreve 1970 quando a vaga não tem um.

    Ele vem como meia-noite em UTC. Passar para o horário de Brasília mostraria um dia a menos.
    """
    if "applicationDeadline" not in vaga:
        return None
    data = _data(vaga, "applicationDeadline")
    return data.date() if data and data.year > 1970 else None

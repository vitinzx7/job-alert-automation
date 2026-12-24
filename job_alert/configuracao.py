"""Lê o que a pessoa quer procurar.

As mensagens de erro não repetem o que foi escrito na configuração, porque o
registro da rodada é público e a configuração pode estar num secret.
"""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from job_alert.texto import simplifica

MAXIMO_DE_BUSCAS = 20

EXEMPLOS = {
    "palavras": 'palavras = ["suporte", "ti"]',
    "estado": 'estado = "SP"',
    "remoto": "remoto = true",
    "niveis": 'niveis = ["estagio", "junior"]',
}
NIVEIS = ("estagio", "trainee", "junior")
ESTADOS = {
    "AC": "Acre",
    "AL": "Alagoas",
    "AP": "Amapá",
    "AM": "Amazonas",
    "BA": "Bahia",
    "CE": "Ceará",
    "DF": "Distrito Federal",
    "ES": "Espírito Santo",
    "GO": "Goiás",
    "MA": "Maranhão",
    "MT": "Mato Grosso",
    "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais",
    "PA": "Pará",
    "PB": "Paraíba",
    "PR": "Paraná",
    "PE": "Pernambuco",
    "PI": "Piauí",
    "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul",
    "RO": "Rondônia",
    "RR": "Roraima",
    "SC": "Santa Catarina",
    "SP": "São Paulo",
    "SE": "Sergipe",
    "TO": "Tocantins",
}


class ErroDeConfiguracao(Exception):
    pass


@dataclass(frozen=True)
class Configuracao:
    palavras: tuple[str, ...]
    estado: str
    remoto: bool
    niveis: tuple[str, ...]

    @property
    def falta(self) -> tuple[str, ...]:
        """Diz quais campos ainda precisam ser preenchidos."""
        campos = {
            "palavras": bool(self.palavras),
            "estado ou remoto": bool(self.estado) or self.remoto,
            "niveis": bool(self.niveis),
        }
        return tuple(campo for campo, preenchido in campos.items() if not preenchido)

    @property
    def buscas(self) -> int:
        """Cada palavra é buscada uma vez no estado e outra em vaga remota."""
        return len(self.palavras) * (bool(self.estado) + self.remoto)


def le_configuracao(arquivo: Path, secreta: str = "") -> Configuracao:
    """Usa a configuração secreta quando ela existe. Senão, lê o arquivo."""
    if secreta.strip():
        return interpreta(secreta)
    try:
        return interpreta(arquivo.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ErroDeConfiguracao(f"Não achei o arquivo {arquivo.name}.") from None
    except UnicodeDecodeError:
        raise ErroDeConfiguracao(f"Salve o arquivo {arquivo.name} em UTF-8.") from None


def interpreta(texto: str) -> Configuracao:
    try:
        dados = tomllib.loads(texto)
    except tomllib.TOMLDecodeError as erro:
        linha = re.search(r"at line (\d+)", str(erro))
        onde = f"na linha {linha[1]}" if linha else "no fim"
        raise ErroDeConfiguracao(
            f"A configuração tem um erro de escrita {onde}. Confira aspas, vírgulas e colchetes."
        ) from None

    if dados.keys() - EXEMPLOS.keys():
        raise ErroDeConfiguracao(
            f"A configuração tem um campo desconhecido. Os aceitos são: {', '.join(EXEMPLOS)}."
        )

    remoto = dados.get("remoto", False)
    if not isinstance(remoto, bool):
        raise _nao_entendi("remoto")

    config = Configuracao(
        palavras=_lista(dados, "palavras"),
        estado=_estado(dados),
        remoto=remoto,
        niveis=tuple(simplifica(nivel) for nivel in _lista(dados, "niveis")),
    )
    if set(config.niveis) - set(NIVEIS):
        raise ErroDeConfiguracao(f"Há um nível desconhecido. Os aceitos são: {', '.join(NIVEIS)}.")
    if config.buscas > MAXIMO_DE_BUSCAS:
        raise ErroDeConfiguracao(
            f"A configuração pede {config.buscas} buscas por rodada, e o limite é "
            f"{MAXIMO_DE_BUSCAS}. Cada palavra conta uma vez para o estado e outra para remoto."
        )
    return config


def _lista(dados: dict[str, Any], campo: str) -> tuple[str, ...]:
    valor = dados.get(campo, [])
    if not isinstance(valor, list) or not all(isinstance(item, str) for item in valor):
        raise _nao_entendi(campo)
    return tuple(item.strip() for item in valor if item.strip())


def _estado(dados: dict[str, Any]) -> str:
    escrito = dados.get("estado", "")
    if not isinstance(escrito, str):
        raise _nao_entendi("estado")
    if not escrito.strip():
        return ""
    for sigla, nome in ESTADOS.items():
        if simplifica(escrito) in (simplifica(sigla), simplifica(nome)):
            return nome
    raise _nao_entendi("estado")


def _nao_entendi(campo: str) -> ErroDeConfiguracao:
    return ErroDeConfiguracao(f"Não entendi o campo {campo}. Exemplo: {EXEMPLOS[campo]}")

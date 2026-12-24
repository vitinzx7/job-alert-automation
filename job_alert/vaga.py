from dataclasses import dataclass, replace
from datetime import datetime

from job_alert.texto import limpa


@dataclass(frozen=True)
class Vaga:
    site: str
    numero: str
    titulo: str
    empresa: str
    estado: str
    remota: bool
    publicada: datetime | None
    descricao: str
    link: str

    @property
    def chave(self) -> str:
        """Identifica a vaga no arquivo de vagas enviadas."""
        return f"{self.site}-{self.numero}"


def limpa_vaga(vaga: Vaga) -> Vaga:
    return replace(
        vaga,
        titulo=limpa(vaga.titulo),
        empresa=limpa(vaga.empresa),
        descricao=limpa(vaga.descricao),
    )

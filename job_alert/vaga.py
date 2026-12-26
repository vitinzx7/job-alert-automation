from dataclasses import dataclass, replace
from datetime import date, datetime

from job_alert.texto import esconde_texto, limpa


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
    prazo: date | None = None
    marcas: tuple[str, ...] = ()
    motivo: str = ""
    """Por que a vaga combina. Só a IA preenche este e o próximo."""
    alerta: str = ""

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
        marcas=("texto escondido no título",) if esconde_texto(vaga.titulo) else (),
    )

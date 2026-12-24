from dataclasses import dataclass
from datetime import datetime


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

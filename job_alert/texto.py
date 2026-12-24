import unicodedata


def simplifica(texto: str) -> str:
    """Tira acento, maiúscula e espaço sobrando, para comparar dois textos."""
    letras = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(letra for letra in letras if not unicodedata.combining(letra))
    return " ".join(sem_acento.lower().split())

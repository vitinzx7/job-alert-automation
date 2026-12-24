import re
import unicodedata

# Só minúscula: "<ESTÁGIO EM TI>" é enfeite de título, e não HTML.
TAG_HTML = re.compile(r"</?[a-z][^<>]*>|<!--[^<>]*>")


def simplifica(texto: str) -> str:
    """Tira acento, maiúscula e espaço sobrando, para comparar dois textos."""
    letras = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(letra for letra in letras if not unicodedata.combining(letra))
    return " ".join(sem_acento.lower().split())


def limpa(texto: str) -> str:
    """Tira HTML e letra invisível, e deixa o texto em uma linha só."""
    visivel = "".join(letra for letra in texto if not _invisivel(letra))
    # A NFKC vem antes de tirar o HTML, porque ela transforma "＜b＞" em "<b>".
    sem_html = TAG_HTML.sub(" ", unicodedata.normalize("NFKC", visivel))
    return " ".join(sem_html.split())


def _invisivel(letra: str) -> bool:
    """O grupo C do Unicode junta controle, formatação e letra sem desenho."""
    return unicodedata.category(letra).startswith("C") and not letra.isspace()

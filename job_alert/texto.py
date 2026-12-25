import re
import unicodedata

# Só minúscula: "<ESTÁGIO EM TI>" é enfeite de título, e não HTML.
TAG_HTML = re.compile(r"</?[a-z][^<>]*>|<!--[^<>]*>")
LINK = re.compile(r"(?:https?://|www\.)\S*", re.IGNORECASE)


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


def esconde_texto(texto: str) -> bool:
    """Diz se o texto tem HTML ou letra invisível."""
    return any(map(_invisivel, texto)) or bool(
        TAG_HTML.search(unicodedata.normalize("NFKC", texto))
    )


def _invisivel(letra: str) -> bool:
    """O grupo C do Unicode junta controle, formatação e letra sem desenho."""
    return unicodedata.category(letra).startswith("C") and not letra.isspace()


def desarma(texto: str, maximo: int = 150) -> str:
    """Prepara para a issue um texto que veio de fora.

    Dentro de crases, o GitHub mostra tudo como texto: @ não avisa ninguém, # não cita outra
    issue, e link, HTML e Markdown não funcionam. A própria crase sai, e o link é quebrado
    porque o programa de e-mail pode deixar qualquer endereço clicável.
    """
    texto = LINK.sub(_quebra_link, limpa(texto)).replace("`", "'")
    if len(texto) > maximo:
        texto = texto[: maximo - 1].rstrip() + "…"
    return f"`{texto or '(vazio)'}`"


def _quebra_link(link: re.Match[str]) -> str:
    """Dá para ler, mas não para clicar: www[.]empresa[.]example."""
    return link[0].replace("://", "[:]//").replace(".", "[.]")

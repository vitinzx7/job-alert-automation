"""Monta a issue que avisa as vagas. O GitHub manda a issue por e-mail."""

from collections.abc import Iterable, Sequence
from datetime import date, timedelta, timezone
from typing import Any

from job_alert.link import nome_do_site
from job_alert.texto import desarma
from job_alert.vaga import Vaga

MAXIMO_POR_AVISO = 20
BRASILIA = timezone(timedelta(hours=-3))


def mais_urgentes_primeiro(vagas: Iterable[Vaga]) -> list[Vaga]:
    """Ordena pelo prazo. A vaga sem prazo vai para o fim."""
    return sorted(vagas, key=lambda vaga: vaga.prazo or date.max)


def monta_aviso(
    vagas: Sequence[Vaga],
    ficaram: int,
    problemas: Sequence[str],
    dono: str,
    da_ia: bool = False,
) -> dict[str, Any]:
    """Devolve o título e o corpo da issue.

    O @ do dono é o que faz o GitHub mandar o e-mail. Atribuir a issue a ele mandaria outro.
    """
    if vagas:
        titulo = "1 vaga nova" if len(vagas) == 1 else f"{len(vagas)} vagas novas"
        partes = [_mostra(numero, vaga) for numero, vaga in enumerate(vagas, start=1)]
    else:
        titulo = "Nenhuma vaga nova"
        partes = ["A busca terminou e não achou vaga nova."]

    if ficaram:
        partes.append(f"Vagas que ficaram para o próximo aviso: {ficaram}.")
    if problemas:
        partes.append(f"Problemas nesta rodada: {' '.join(problemas)}")
    partes.append(f"Aviso para @{dono}.")
    aviso = {"title": titulo, "body": "\n\n".join(partes)}
    if da_ia:
        return aviso | {"title": f"[IA] {titulo}", "labels": ["ia"]}
    return aviso


def _mostra(numero: int, vaga: Vaga) -> str:
    lugar = "remota" if vaga.remota else desarma(vaga.estado or "lugar não informado")
    linhas = [f"{numero}. {desarma(vaga.titulo)}", f"{desarma(vaga.empresa)}, {lugar}"]
    if vaga.prazo:
        linhas.append(f"Inscrição até {vaga.prazo:%d/%m/%Y}")
    if vaga.publicada:
        linhas.append(f"Publicada em {vaga.publicada.astimezone(BRASILIA):%d/%m/%Y}")
    if vaga.marcas:
        linhas.append(f"Atenção: {', '.join(vaga.marcas)}.")
    if vaga.motivo:
        linhas.append(f"Por que combina: {desarma(vaga.motivo, 300)}")
    if vaga.alerta:
        linhas.append(f"Confira antes: {desarma(vaga.alerta, 300)}")
    if vaga.link:
        onde = "" if vaga.site == "gupy" else f" em {nome_do_site(vaga.link)}"
        linhas.append(f"[Abrir a vaga{onde}]({vaga.link})")
    return "\n   ".join(linhas)

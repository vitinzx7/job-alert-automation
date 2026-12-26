"""Procura vagas de TI e avisa por uma issue do GitHub."""

import os
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

from job_alert import gupy
from job_alert.aviso import (
    BRASILIA,
    MAXIMO_POR_AVISO,
    mais_urgentes_primeiro,
    monta_aviso,
)
from job_alert.configuracao import Configuracao, ErroDeConfiguracao, le_configuracao
from job_alert.enviadas import (
    ARQUIVO_DA_IA,
    ArquivoComDefeito,
    Enviadas,
    le_enviadas,
    salva_enviadas,
    tira_repetidas,
)
from job_alert.filtro import filtra
from job_alert.github import ErroDoGitHub, GitHub, conecta
from job_alert.ia import le_entregas
from job_alert.link import confere_link
from job_alert.vaga import Vaga, limpa_vaga


class NenhumSite(Exception):
    pass


ERROS = (ErroDeConfiguracao, ArquivoComDefeito, ErroDoGitHub, gupy.FormatoMudou, NenhumSite)


def main(endereco: str = gupy.ENDERECO, ritmo: gupy.Ritmo = gupy.Ritmo()) -> int:
    try:
        config = le_configuracao(Path("config.toml"), os.environ.get("CONFIG", ""))
        if config.falta:
            print(f"Falta preencher na configuração: {', '.join(config.falta)}.")
            return 0

        github = conecta()
        # Vem antes da busca porque, se um arquivo estiver com defeito, não adianta ocupar a Gupy.
        enviadas = le_enviadas(github)
        enviadas_da_ia = le_enviadas(github, ARQUIVO_DA_IA)
    except ERROS as erro:
        print(erro, file=sys.stderr)
        return 1

    ja_foram = {*enviadas.chaves, *enviadas_da_ia.chaves}
    partes: tuple[Callable[[], None], ...] = (
        lambda: avisa_as_da_ia(github, enviadas_da_ia, ja_foram),
        lambda: avisa_as_da_busca(config, github, enviadas, ja_foram, endereco, ritmo),
    )
    codigo = 0
    for parte in partes:
        # Uma parte que falha não impede a outra.
        try:
            parte()
        except ERROS as erro:
            print(erro, file=sys.stderr)
            codigo = 1
    return codigo


def avisa_as_da_ia(github: GitHub, enviadas: Enviadas, ja_foram: set[str]) -> None:
    entregas = le_entregas(github)
    if not entregas.lidas:
        return

    novas = tira_repetidas(entregas.vagas, ja_foram)
    # O defeito também é anotado, para o aviso sobre ele chegar uma vez só.
    defeitos = {f"defeito-{nome}": nome for nome in entregas.com_defeito}
    defeitos = {chave: nome for chave, nome in defeitos.items() if chave not in ja_foram}
    print(
        f"A IA deixou {len(entregas.vagas)} vagas em {entregas.lidas} entregas, "
        f"{len(entregas.com_defeito)} com defeito."
    )
    print(f"Vagas da IA que ainda não foram enviadas: {len(novas)}.")
    if novas or defeitos:
        problemas = [f"Não deu para ler a entrega {nome} da IA." for nome in defeitos.values()]
        avisa(github, enviadas, ja_foram, novas, problemas, tuple(defeitos), da_ia=True)


def avisa_as_da_busca(
    config: Configuracao,
    github: GitHub,
    enviadas: Enviadas,
    ja_foram: set[str],
    endereco: str,
    ritmo: gupy.Ritmo,
) -> None:
    achado = gupy.busca(config, endereco, ritmo)
    # O registro da rodada é público, então só mostra contagens.
    print(
        f"A Gupy respondeu {achado.respostas} de {config.buscas} buscas "
        f"e trouxe {len(achado.vagas)} vagas."
    )
    if not achado.respostas:
        raise NenhumSite(" ".join(["Nenhum site respondeu.", *achado.problemas]))

    escolhidas = filtra(map(limpa_vaga, achado.vagas), config, datetime.now(UTC))
    marcadas = sum(bool(vaga.marcas) for vaga in escolhidas)
    print(f"Passaram {len(escolhidas)} no filtro, {marcadas} com dúvida.")

    novas = tira_repetidas(escolhidas, ja_foram)
    print(f"Vagas que ainda não foram enviadas: {len(novas)}.")

    # Quem aperta o botão espera uma resposta, mesmo que seja "nenhuma vaga nova".
    if novas or os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        avisa(github, enviadas, ja_foram, novas, achado.problemas)


def avisa(
    github: GitHub,
    enviadas: Enviadas,
    ja_foram: set[str],
    novas: Sequence[Vaga],
    problemas: Sequence[str],
    defeitos: Sequence[str] = (),
    da_ia: bool = False,
) -> None:
    vao = [confere_link(vaga) for vaga in mais_urgentes_primeiro(novas)[:MAXIMO_POR_AVISO]]
    aviso = monta_aviso(vao, len(novas) - len(vao), problemas, github.dono, da_ia)
    github.pede("POST", "issues", aviso)
    print(f"Vagas enviadas no aviso: {len(vao)}.")

    # Vem depois do aviso. Se uma das partes falhar, a vaga repete, e repetir é melhor que perder.
    chaves = [*(vaga.chave for vaga in vao), *defeitos]
    ja_foram.update(chaves)
    salva_enviadas(github, enviadas, chaves, datetime.now(BRASILIA).date())


if __name__ == "__main__":
    raise SystemExit(main())

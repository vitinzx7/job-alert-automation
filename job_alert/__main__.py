"""Procura vagas de TI e avisa por uma issue do GitHub."""

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from job_alert import gupy
from job_alert.aviso import (
    BRASILIA,
    MAXIMO_POR_AVISO,
    mais_urgentes_primeiro,
    monta_aviso,
)
from job_alert.configuracao import ErroDeConfiguracao, le_configuracao
from job_alert.enviadas import ArquivoComDefeito, le_enviadas, salva_enviadas, tira_repetidas
from job_alert.filtro import filtra
from job_alert.github import ErroDoGitHub, conecta
from job_alert.link import confere_link
from job_alert.vaga import limpa_vaga


def main(endereco: str = gupy.ENDERECO, ritmo: gupy.Ritmo = gupy.Ritmo()) -> int:
    try:
        return roda(endereco, ritmo)
    except (ErroDeConfiguracao, ArquivoComDefeito, ErroDoGitHub, gupy.FormatoMudou) as erro:
        print(erro, file=sys.stderr)
        return 1


def roda(endereco: str, ritmo: gupy.Ritmo) -> int:
    config = le_configuracao(Path("config.toml"), os.environ.get("CONFIG", ""))
    if config.falta:
        print(f"Falta preencher na configuração: {', '.join(config.falta)}.")
        return 0

    github = conecta()
    # Vem antes da busca porque, se o arquivo estiver com defeito, não adianta ocupar a Gupy.
    enviadas = le_enviadas(github)
    achado = gupy.busca(config, endereco, ritmo)
    # O registro da rodada é público, então só mostra contagens.
    print(
        f"A Gupy respondeu {achado.respostas} de {config.buscas} buscas "
        f"e trouxe {len(achado.vagas)} vagas."
    )
    if not achado.respostas:
        print("Nenhum site respondeu.", *achado.problemas, file=sys.stderr)
        return 1

    escolhidas = filtra(map(limpa_vaga, achado.vagas), config, datetime.now(UTC))
    marcadas = sum(bool(vaga.marcas) for vaga in escolhidas)
    print(f"Passaram {len(escolhidas)} no filtro, {marcadas} com dúvida.")

    novas = tira_repetidas(escolhidas, enviadas)
    print(f"Vagas que ainda não foram enviadas: {len(novas)}.")

    # Quem aperta o botão espera uma resposta, mesmo que seja "nenhuma vaga nova".
    pelo_botao = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    if not novas and not pelo_botao:
        return 0

    vao = [confere_link(vaga) for vaga in mais_urgentes_primeiro(novas)[:MAXIMO_POR_AVISO]]
    aviso = monta_aviso(vao, len(novas) - len(vao), achado.problemas, github.dono)
    github.pede("POST", "issues", aviso)
    print(f"Vagas enviadas no aviso: {len(vao)}.")

    # Vem depois do aviso. Se uma das partes falhar, a vaga repete, e repetir é melhor que perder.
    salva_enviadas(github, enviadas, vao, datetime.now(BRASILIA).date())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

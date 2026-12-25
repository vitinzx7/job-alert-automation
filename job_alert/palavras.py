"""Palavras que o filtro procura no título e na descrição.

Escreva sem acento e em minúscula. O filtro só aceita a palavra inteira, e o espaço também vale
por hífen ou por nada: "help desk" acha "help-desk" e "helpdesk".
"""

import re
from collections.abc import Iterable

NIVEIS = {
    "estagio": (
        "estagio",
        "estagios",
        "estagiario",
        "estagiaria",
        "estagiarios",
        "estagiarias",
        "intern",
        "internship",
    ),
    "trainee": ("trainee", "trainees"),
    "junior": ("junior", "juniores", "jr", "n1", "l1", "nivel 1", "nivel i"),
}

TI = (
    "ti",
    "t.i",
    "tic",
    "tecnologia",
    "informatica",
    "computacao",
    "sistemas",
    "software",
    "hardware",
    "suporte",
    "help desk",
    "service desk",
    "field service",
    "redes",
    "noc",
    "linux",
    "cloud",
    "nuvem",
    "aws",
    "azure",
    "dev",
    "devops",
    "desenvolvedor",
    "desenvolvedora",
    "programador",
    "programadora",
    "front end",
    "back end",
    "full stack",
    "mobile",
    "java",
    "javascript",
    "python",
    "php",
    "react",
    "node",
    "sql",
    ".net",
    "c#",
    "qa",
    "erp",
    "sap",
    "dados",
    "data science",
    "data scientist",
    "data analyst",
    "data engineer",
    "analytics",
    "bi",
    "business intelligence",
    "ia",
    "inteligencia artificial",
    "machine learning",
    "rpa",
    "seguranca da informacao",
    "seguranca cibernetica",
    "ciberseguranca",
    "cyber",
    "cybersecurity",
    "soc",
    "pentest",
)

# Contêm uma palavra da lista acima, mas são de outra área.
OUTRA_AREA = ("redes sociais", "suporte comercial", "suporte administrativo")

# Curso citado na descrição, para o título que não deixa claro se a vaga é de TI.
CURSOS_DE_TI = (
    "desenvolvimento de sistemas",
    "sistemas de informacao",
    "ciencia da computacao",
    "ciencias da computacao",
    "engenharia da computacao",
    "engenharia de computacao",
    "engenharia de software",
    "ciencia de dados",
    "redes de computadores",
    "tecnologia da informacao",
)


def alguma_de(palavras: Iterable[str]) -> re.Pattern[str]:
    opcoes = "|".join(
        "[ -]?".join(re.escape(parte) for parte in palavra.split()) for palavra in palavras
    )
    # O \b não serve: ele trata o "_" como letra, e há título como "ESTAGIO_TI_2027".
    return re.compile(rf"(?<![a-z0-9])(?:{opcoes})(?![a-z0-9])")

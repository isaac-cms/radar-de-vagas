"""Leitura do currículo: o que a pessoa já usou e o que ainda está estudando."""

import re
from dataclasses import dataclass

from .habilidades import COMPROVA, encontrar
from .texto import sem_acentos, separar_frases

ESTUDANDO = re.compile(r"\b(?:estudando|aprendendo|em estudo|em aprendizado|estudos? em andamento|quero aprender)\b")
NEGADO = re.compile(r"\b(?:nao (?:tenho|possuo|conheco|sei|usei)|sem experiencia|nunca usei)\b")
NIVEL_DE_IDIOMA = {"basic": 1, "intermediari": 2, "avancad": 3, "advanced": 3, "tecnic": 1, "fluent": 4, "nativ": 4}


@dataclass
class Curriculo:
    usadas: set[str]
    estudando: set[str]
    comprovadas_por: dict[str, str]
    ingles: int


def nivel_de_ingles(texto: str) -> int:
    """De 0 (não informado) a 4 (fluente)."""
    achado = re.search(r"\b(?:ingles|english)\b[^.\n;]{0,25}", sem_acentos(texto))
    trecho = achado.group() if achado else ""
    return max((valor for raiz, valor in NIVEL_DE_IDIOMA.items() if raiz in trecho), default=0)


def ler_curriculo(texto: str) -> Curriculo:
    simples = sem_acentos(texto)
    citacoes = encontrar(texto)
    usadas: set[str] = set()
    estudando: set[str] = set()
    secao_de_estudo = False

    for inicio, fim in separar_frases(texto):
        frase = simples[inicio:fim]
        nomes = {citacao.nome for citacao in citacoes if inicio <= citacao.inicio < fim}
        em_estudo = bool(ESTUDANDO.search(frase))
        if NEGADO.search(frase):
            continue
        if em_estudo and not nomes:
            secao_de_estudo = True
            continue
        if not nomes or frase.strip().endswith(":"):
            secao_de_estudo = False
        (estudando if em_estudo or secao_de_estudo else usadas).update(nomes)

    comprovadas_por: dict[str, str] = {}
    for origem in sorted(usadas):
        for nome in COMPROVA.get(origem, ()):
            if nome not in usadas:
                comprovadas_por.setdefault(nome, origem)
    return Curriculo(usadas, estudando - usadas - set(comprovadas_por), comprovadas_por, nivel_de_ingles(texto))

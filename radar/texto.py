"""Preparação do texto, sem perder a posição de cada letra no original."""

import re
import unicodedata

FIM_DE_FRASE = re.compile(r"[.!?;](?=\s|$)|\n|</li>|<br ?/?>")


def sem_acentos(texto: str) -> str:
    """Tira acentos e maiúsculas mantendo o mesmo tamanho, para as posições continuarem valendo."""
    letras = []
    for letra in texto:
        simples = unicodedata.normalize("NFKD", letra)[0].lower()
        letras.append(simples if len(simples) == 1 else letra)
    return "".join(letras)


def separar_frases(texto: str) -> list[tuple[int, int]]:
    """Devolve o início e o fim de cada frase ou linha com conteúdo."""
    frases, inicio = [], 0
    for fim in [*(achado.end() for achado in FIM_DE_FRASE.finditer(texto)), len(texto)]:
        if texto[inicio:fim].strip():
            frases.append((inicio, fim))
        inicio = fim
    return frases

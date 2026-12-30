"""Leitura da vaga: o que é obrigatório, o que é diferencial e os dados gerais."""

import re
from dataclasses import dataclass, field
from itertools import pairwise

from .habilidades import Citacao, encontrar
from .texto import sem_acentos, separar_frases

DIFERENCIAL = re.compile(
    r"\b(?:diferencia(?:l|is)|desejave(?:l|is)|desejamos|sera um plus|(?:e|sao) um plus|nice to have|bonus points?|"
    r"nao (?:e |sao )?obrigatori[oa]s?|opciona(?:l|is))\b"
)
OBRIGATORIO = re.compile(
    r"\b(?:requisitos?|obrigatori[oa]s?|o que (?:esperamos|buscamos|procuramos|voce precisa)|necessari[oa]s?|"
    r"qualificacoes|conhecimentos?|habilidades|perfil|requirements?|must[- ]haves?|what we(?:'re| are) looking for)\b"
)
# Seções que citam tecnologias sem dizer se são exigidas.
CITADO = re.compile(
    r"\b(?:stack|tecnologias|descricao|responsabilidades|atividades|atribuicoes|desafios?|dia a dia|"
    r"o que voce vai|what you(?:'ll| will)|responsibilities|a vaga)\b"
)
FORA_DO_ASSUNTO = re.compile(
    r"\b(?:beneficios?|oferecemos|sobre (?:a|nos|o)(?: empresa)?|quem somos|como se candidatar|como aplicar|"
    r"processo seletivo|remuneracao|salario|local|horario|contratacao|localizacao|confirmacoes|"
    r"about (?:us|the company)|benefits|how to apply)\b"
)

NIVEIS = [
    ("Estágio", r"\bestag(?:io|iari[oa]s?)\b|\bintern(?:ship)?\b"),
    ("Júnior", r"\bjunior\b|\bjr\b|\bearly career\b|\bentry[- ]level\b"),
    ("Pleno", r"\bpleno\b|\bpl\b|\bmid[- ]level\b"),
    ("Sênior", r"\bsenior\b|\bsr\b"),
]
MODALIDADES = [
    ("Remoto", r"\bremot[oa]\b|\bhome ?office\b|\bremote\b"),
    ("Híbrido", r"\bhibrid[oa]\b"),
    ("Presencial", r"\bpresencia(?:l|is)\b(?! \d)"),
]
ANOS = re.compile(r"\b(\d{1,2})\s*(?:\+|a \d+|ou mais)?\s*anos?\b(?=[^.\n]{0,40}\b(?:experiencia|atuacao)\b)")
ANOS_DEPOIS = re.compile(r"\bexperiencia\b[^.\n]{0,40}?\b(\d{1,2})\s*(?:\+|a \d+|ou mais)?\s*anos?\b")


@dataclass
class Requisito:
    """Uma ou mais habilidades; com várias, basta atender a uma delas."""

    opcoes: list[str]
    citacoes: list[Citacao] = field(default_factory=list)
    secoes: set[str] = field(default_factory=set)

    @property
    def obrigatorio(self) -> bool:
        """Uma citação solta conta como exigida, a não ser que outra parte diga que é diferencial."""
        return "obrigatorio" in self.secoes or "diferencial" not in self.secoes


@dataclass
class Vaga:
    requisitos: list[Requisito] = field(default_factory=list)
    niveis: list[str] = field(default_factory=list)
    modalidades: list[str] = field(default_factory=list)
    anos_de_experiencia: int | None = None


def _achar_niveis(texto: str) -> list[str]:
    """O título manda. O resto do texto pode citar outros níveis, como "apoio de pessoas seniores"."""
    for trecho in (texto.strip().split("\n")[0], texto):
        if niveis := [nome for nome, padrao in NIVEIS if re.search(padrao, trecho)]:
            return niveis
    return []


def _e_titulo(linha: str) -> bool:
    linha = linha.strip()
    return len(linha) <= 60 and not linha.endswith(".") and (
        linha.startswith(("#", "**")) or linha.endswith((":", "?")) or not re.match(r"[-*•·–\d]", linha)
    ) and "," not in linha


# Aceita um termo desconhecido no meio da lista: "FastAPI, Celery, Docker ou AWS".
LIGACAO = r"\s*(?:,(?: [\w .+#-]{1,25},)?|/|,? ?(?:e/ou|ou|and/or|or))\s*(?:em |com )?"


def _agrupar(texto: str, citacoes: list[Citacao]) -> list[list[Citacao]]:
    """Junta alternativas: em "Python, Java ou Node.js", basta conhecer uma."""
    grupos: list[list[Citacao]] = []
    listas: list[list[Citacao]] = []
    for citacao in citacoes:
        ligacao = texto[listas[-1][-1].fim:citacao.inicio] if listas else None
        if ligacao is not None and re.fullmatch(LIGACAO, ligacao):
            listas[-1].append(citacao)
        else:
            listas.append([citacao])
    for lista in listas:
        ligacoes = [texto[a.fim:b.inicio] for a, b in pairwise(lista)]
        if any(re.search(r"\b(?:ou|or)\b", ligacao) for ligacao in ligacoes):
            grupos.append(lista)
        else:
            grupos.extend([citacao] for citacao in lista)
    return grupos


def _tirar_repetidos(requisitos: list[Requisito]) -> list[Requisito]:
    """Decide entre "Python ou Java" e "Python" sozinho, quando a vaga tem os dois."""
    grupos = [requisito for requisito in requisitos if len(requisito.opcoes) > 1]
    sozinhos = [requisito for requisito in requisitos if len(requisito.opcoes) == 1]
    pedidos = {requisito.opcoes[0] for requisito in sozinhos if requisito.secoes - {"citado"}}
    grupos = [grupo for grupo in grupos if not pedidos & set(grupo.opcoes)]
    em_grupo = {nome for grupo in grupos if grupo.secoes - {"citado"} for nome in grupo.opcoes}
    sozinhos = [requisito for requisito in sozinhos if requisito.opcoes[0] not in em_grupo]
    return sorted(grupos + sozinhos, key=lambda requisito: requisito.citacoes[0].inicio)


SECOES = [
    ("diferencial", DIFERENCIAL),
    ("fora", FORA_DO_ASSUNTO),
    ("obrigatorio", OBRIGATORIO),
    ("citado", CITADO),
]


def ler_vaga(texto: str) -> Vaga:
    simples = sem_acentos(texto)
    citacoes = encontrar(texto)
    por_opcoes: dict[frozenset[str], Requisito] = {}
    secao = "citado"

    for inicio, fim in separar_frases(texto):
        frase = simples[inicio:fim]
        if _e_titulo(frase):
            # A ordem importa: "Requisitos desejáveis" é diferencial.
            secao = next((nome for nome, padrao in SECOES if padrao.search(frase)), secao)

        if secao == "fora":
            continue
        secao_da_frase = "diferencial" if DIFERENCIAL.search(frase) else secao
        for grupo in _agrupar(simples, [c for c in citacoes if inicio <= c.inicio < fim]):
            opcoes = list(dict.fromkeys(citacao.nome for citacao in grupo))
            requisito = por_opcoes.setdefault(frozenset(opcoes), Requisito(opcoes))
            requisito.secoes.add(secao_da_frase)
            requisito.citacoes.extend(grupo)

    requisitos = _tirar_repetidos(list(por_opcoes.values()))

    anos = [int(numero) for padrao in (ANOS, ANOS_DEPOIS) for numero in padrao.findall(simples)]
    modalidades = [nome for nome, padrao in MODALIDADES if re.search(padrao, simples)]
    if "Híbrido" in modalidades:
        modalidades = ["Híbrido"]
    return Vaga(
        requisitos=requisitos,
        niveis=_achar_niveis(simples),
        modalidades=modalidades,
        anos_de_experiencia=max(anos, default=None),
    )

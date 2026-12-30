"""Compara o currículo com a vaga e explica cada ponto."""

from dataclasses import dataclass, field
from typing import Literal

from .curriculo import Curriculo, ler_curriculo, nivel_de_ingles
from .habilidades import AREA, Citacao, parecidas_com
from .vaga import Requisito, ler_vaga

Situacao = Literal["atende", "estudando", "parecida", "falta"]

TAMANHO_MAXIMO = 20_000
PESO_OBRIGATORIO, PESO_DIFERENCIAL = 3, 1
VALOR: dict[Situacao, float] = {"atende": 1.0, "estudando": 0.5, "parecida": 0.5, "falta": 0.0}
MINIMO_DE_REQUISITOS = 4


@dataclass
class Item:
    nome: str
    area: str
    obrigatorio: bool
    situacao: Situacao
    motivo: str
    citacoes: list[Citacao]


@dataclass
class Comparacao:
    compatibilidade: int | None
    itens: list[Item] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    niveis: list[str] = field(default_factory=list)
    modalidades: list[str] = field(default_factory=list)


def _avaliar(nome: str, curriculo: Curriculo, ingles_da_vaga: int) -> tuple[Situacao, str]:
    if nome == "Inglês" and nome in curriculo.usadas and curriculo.ingles < ingles_da_vaga:
        return "parecida", "Seu currículo cita inglês, mas a vaga pede um nível maior ou que você não informou."
    if nome in curriculo.usadas:
        return "atende", "Está no seu currículo."
    if nome in curriculo.comprovadas_por:
        return "atende", f"Seu currículo mostra isso por meio de {curriculo.comprovadas_por[nome]}."
    if nome in curriculo.estudando:
        return "estudando", "Você está estudando."
    if conhecidas := sorted(parecidas_com(nome) & curriculo.usadas):
        return "parecida", f"Você conhece {conhecidas[0]}, que é parecido."
    return "falta", "Não encontrei no seu currículo."


def _criar_item(requisito: Requisito, curriculo: Curriculo, ingles_da_vaga: int) -> Item:
    avaliacoes = [(*_avaliar(nome, curriculo, ingles_da_vaga), nome) for nome in requisito.opcoes]
    situacao, motivo, melhor = max(avaliacoes, key=lambda avaliacao: VALOR[avaliacao[0]])
    if len(requisito.opcoes) > 1 and situacao != "falta":
        motivo = f"A vaga aceita qualquer uma, e {melhor} combina com você. {motivo}"
    return Item(
        nome=" ou ".join(requisito.opcoes),
        area=AREA[requisito.opcoes[0]],
        obrigatorio=requisito.obrigatorio,
        situacao=situacao,
        motivo=motivo,
        citacoes=requisito.citacoes,
    )


def comparar(vaga: str, curriculo: str) -> Comparacao:
    lida = ler_vaga(vaga[:TAMANHO_MAXIMO])
    pessoa = ler_curriculo(curriculo[:TAMANHO_MAXIMO])
    ingles = nivel_de_ingles(vaga)
    itens = [_criar_item(requisito, pessoa, ingles) for requisito in lida.requisitos]
    # Primeiro o que é obrigatório; dentro disso, o que falta.
    itens.sort(key=lambda item: (not item.obrigatorio, VALOR[item.situacao]))

    avisos = []
    if lida.anos_de_experiencia:
        plural = "anos" if lida.anos_de_experiencia > 1 else "ano"
        avisos.append(f"A vaga fala em {lida.anos_de_experiencia} {plural} de experiência. A nota não considera isso.")
    if lida.niveis and not {"Estágio", "Júnior"} & set(lida.niveis):
        avisos.append(f"O nível citado é {' ou '.join(lida.niveis).lower()}. A nota compara só habilidades.")

    compatibilidade = None
    if len(itens) >= MINIMO_DE_REQUISITOS:
        pesos = [PESO_OBRIGATORIO if item.obrigatorio else PESO_DIFERENCIAL for item in itens]
        soma = sum(peso * VALOR[item.situacao] for peso, item in zip(pesos, itens))
        compatibilidade = round(100 * soma / sum(pesos))
    else:
        avisos.append("Reconheci poucas habilidades nesta vaga para dar uma nota. Confira se colou o texto completo.")

    return Comparacao(compatibilidade, itens, avisos, lida.niveis, lida.modalidades)

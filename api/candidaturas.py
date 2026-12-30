"""Vagas que a pessoa acompanha. Cada conta só enxerga as próprias."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .banco import Candidatura, Conta
from .contas import ContaAtual, Sessao

rotas = APIRouter(prefix="/candidaturas", tags=["candidaturas"])

Situacao = Literal["salva", "enviada", "entrevista", "oferta", "encerrada"]


class NovaCandidatura(BaseModel):
    titulo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    link: Annotated[HttpUrl, Field(max_length=2000)] | None = None
    compatibilidade: Annotated[int, Field(ge=0, le=100)] | None = None
    faltando: Annotated[list[Annotated[str, StringConstraints(max_length=200)]], Field(max_length=100)] = []


class Mudanca(BaseModel):
    situacao: Situacao


class CandidaturaSalva(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    link: str | None
    compatibilidade: int | None
    faltando: list[str]
    situacao: Situacao
    criada_em: datetime


def _buscar(sessao: Session, conta: Conta, numero: int) -> Candidatura:
    candidatura = sessao.scalar(
        select(Candidatura).where(Candidatura.id == numero, Candidatura.conta_id == conta.id)
    )
    if not candidatura:
        raise HTTPException(404, "Candidatura não encontrada.")
    return candidatura


@rotas.get("")
def listar(conta: ContaAtual, sessao: Sessao) -> list[CandidaturaSalva]:
    consulta = select(Candidatura).where(Candidatura.conta_id == conta.id).order_by(Candidatura.id.desc())
    return [CandidaturaSalva.model_validate(candidatura) for candidatura in sessao.scalars(consulta)]


@rotas.post("", status_code=201)
def criar(nova: NovaCandidatura, conta: ContaAtual, sessao: Sessao) -> CandidaturaSalva:
    candidatura = Candidatura(**nova.model_dump(mode="json"), conta_id=conta.id)
    sessao.add(candidatura)
    try:
        sessao.commit()
    except IntegrityError:
        raise HTTPException(409, "Você já acompanha essa vaga.") from None
    return CandidaturaSalva.model_validate(candidatura)


@rotas.patch("/{numero}")
def mudar(numero: int, mudanca: Mudanca, conta: ContaAtual, sessao: Sessao) -> CandidaturaSalva:
    candidatura = _buscar(sessao, conta, numero)
    candidatura.situacao = mudanca.situacao
    sessao.commit()
    return CandidaturaSalva.model_validate(candidatura)


@rotas.delete("/{numero}", status_code=204)
def remover(numero: int, conta: ContaAtual, sessao: Sessao) -> None:
    sessao.delete(_buscar(sessao, conta, numero))
    sessao.commit()

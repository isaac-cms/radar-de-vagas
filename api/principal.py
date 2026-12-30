"""API do Radar de vagas. Documentação interativa em /docs."""

from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import text

from radar import comparar
from radar.comparar import TAMANHO_MAXIMO

from . import candidaturas, contas
from .contas import Sessao

PASTA = Path(__file__).parent.parent
TextoLongo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAXIMO)]

app = FastAPI(title="Radar de vagas", version="1.0.0")
rotas = APIRouter(prefix="/api")


class Pedido(BaseModel):
    curriculo: TextoLongo
    vagas: Annotated[list[TextoLongo], Field(min_length=1, max_length=200)]


class Item(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nome: str
    area: str
    obrigatorio: bool
    situacao: Literal["atende", "estudando", "parecida", "falta"]
    motivo: str


class Resultado(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    compatibilidade: int | None
    itens: list[Item]
    avisos: list[str]
    niveis: list[str]
    modalidades: list[str]


@rotas.post("/comparacoes", tags=["comparação"])
def criar_comparacoes(pedido: Pedido) -> list[Resultado]:
    """Compara o currículo com cada vaga, na mesma ordem. Nenhum dos textos é guardado."""
    return [Resultado.model_validate(comparar(vaga, pedido.curriculo)) for vaga in pedido.vagas]


@rotas.get("/saude", tags=["saúde"])
def ver_saude(sessao: Sessao) -> dict[str, str]:
    sessao.execute(text("SELECT 1"))
    return {"situacao": "ok"}


rotas.include_router(contas.rotas)
rotas.include_router(candidaturas.rotas)
app.include_router(rotas)


@app.get("/", include_in_schema=False)
def abrir_pagina() -> FileResponse:
    return FileResponse(PASTA / "index.html")


app.mount("/pagina", StaticFiles(directory=PASTA / "pagina"))

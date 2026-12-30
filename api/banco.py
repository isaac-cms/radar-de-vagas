"""Tabelas e conexão com o PostgreSQL."""

import os
from collections.abc import Iterator
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint, create_engine, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

ENDERECO = os.environ.get("DATABASE_URL", "postgresql+psycopg://radar:somente-local@localhost:5432/radar")

motor = create_engine(ENDERECO, pool_pre_ping=True)
CriarSessao = sessionmaker(motor)

SITUACOES = ("salva", "enviada", "entrevista", "oferta", "encerrada")


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class Conta(Base):
    __tablename__ = "contas"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha: Mapped[str] = mapped_column(String(200))
    falhas: Mapped[int] = mapped_column(default=0)
    bloqueada_ate: Mapped[datetime | None]
    criada_em: Mapped[datetime] = mapped_column(server_default=func.now())


class Acesso(Base):
    """Um login ativo. Guarda só o resumo do código que fica no cookie."""

    __tablename__ = "acessos"

    codigo: Mapped[str] = mapped_column(String(64), primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"), index=True)
    expira_em: Mapped[datetime]


class Candidatura(Base):
    __tablename__ = "candidaturas"
    __table_args__ = (
        CheckConstraint(f"situacao IN {SITUACOES}", name="situacao_valida"),
        CheckConstraint("compatibilidade BETWEEN 0 AND 100", name="compatibilidade_valida"),
        UniqueConstraint("conta_id", "link", name="uma_por_vaga"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas.id", ondelete="CASCADE"), index=True)
    titulo: Mapped[str] = mapped_column(String(300))
    link: Mapped[str | None] = mapped_column(String(2000))
    compatibilidade: Mapped[int | None]
    faltando: Mapped[list[str]] = mapped_column(ARRAY(String(200)))
    situacao: Mapped[str] = mapped_column(String(20), default="salva")
    criada_em: Mapped[datetime] = mapped_column(server_default=func.now())
    atualizada_em: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


def abrir_sessao() -> Iterator[Session]:
    with CriarSessao() as sessao:
        yield sessao

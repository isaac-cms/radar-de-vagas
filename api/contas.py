"""Criar conta, entrar e sair."""

import os
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .banco import Acesso, Conta, abrir_sessao
from .seguranca import SENHA_FALSA, conferir_senha, criar_codigo, proteger_senha, resumir

rotas = APIRouter(tags=["conta"])
Sessao = Annotated[Session, Depends(abrir_sessao)]

NOME_DO_COOKIE = "acesso"
DURACAO = timedelta(days=7)
MAXIMO_DE_FALHAS = 5
BLOQUEIO = timedelta(minutes=5)
COOKIE_SEGURO = os.environ.get("COOKIE_SEGURO", "nao") == "sim"


class Credenciais(BaseModel):
    email: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
    ]
    senha: Annotated[str, StringConstraints(min_length=10, max_length=200)]


class ContaPublica(BaseModel):
    email: str


def conta_atual(sessao: Sessao, acesso: Annotated[str | None, Cookie()] = None) -> Conta:
    conta = acesso and sessao.scalar(
        select(Conta).join(Acesso).where(Acesso.codigo == resumir(acesso), Acesso.expira_em > datetime.now(UTC))
    )
    if not conta:
        raise HTTPException(401, "Entre na sua conta para continuar.")
    return conta


ContaAtual = Annotated[Conta, Depends(conta_atual)]


def _abrir_acesso(sessao: Session, conta: Conta, resposta: Response) -> ContaPublica:
    codigo, agora = criar_codigo(), datetime.now(UTC)
    sessao.execute(delete(Acesso).where(Acesso.expira_em <= agora))
    sessao.add(Acesso(codigo=resumir(codigo), conta_id=conta.id, expira_em=agora + DURACAO))
    email = conta.email
    sessao.commit()
    resposta.set_cookie(
        NOME_DO_COOKIE,
        codigo,
        max_age=int(DURACAO.total_seconds()),
        httponly=True,
        samesite="strict",
        secure=COOKIE_SEGURO,
    )
    return ContaPublica(email=email)


@rotas.post("/conta", status_code=201)
def criar_conta(credenciais: Credenciais, sessao: Sessao, resposta: Response) -> ContaPublica:
    conta = Conta(email=credenciais.email, senha=proteger_senha(credenciais.senha))
    sessao.add(conta)
    try:
        sessao.flush()
    except IntegrityError:
        raise HTTPException(409, "Já existe uma conta com esse e-mail.") from None
    return _abrir_acesso(sessao, conta, resposta)


@rotas.post("/acesso")
def entrar(credenciais: Credenciais, sessao: Sessao, resposta: Response) -> ContaPublica:
    # A linha fica travada até o fim, para tentativas ao mesmo tempo não driblarem a contagem.
    conta = sessao.scalar(select(Conta).where(Conta.email == credenciais.email).with_for_update())
    agora = datetime.now(UTC)
    if conta and conta.bloqueada_ate and conta.bloqueada_ate > agora:
        raise HTTPException(429, "Muitas tentativas. Espere 5 minutos e tente de novo.")

    senha_certa = conferir_senha(credenciais.senha, conta.senha if conta else SENHA_FALSA)
    if not conta or not senha_certa:
        if conta:
            conta.falhas += 1
            if conta.falhas >= MAXIMO_DE_FALHAS:
                conta.falhas, conta.bloqueada_ate = 0, agora + BLOQUEIO
            sessao.commit()
        raise HTTPException(401, "E-mail ou senha incorretos.")

    conta.falhas, conta.bloqueada_ate = 0, None
    return _abrir_acesso(sessao, conta, resposta)


@rotas.delete("/acesso", status_code=204)
def sair(sessao: Sessao, resposta: Response, acesso: Annotated[str | None, Cookie()] = None) -> None:
    if acesso:
        sessao.execute(delete(Acesso).where(Acesso.codigo == resumir(acesso)))
        sessao.commit()
    resposta.delete_cookie(NOME_DO_COOKIE)


@rotas.get("/conta")
def ver_conta(conta: ContaAtual) -> ContaPublica:
    return ContaPublica(email=conta.email)


@rotas.delete("/conta", status_code=204)
def apagar_conta(conta: ContaAtual, sessao: Sessao, resposta: Response) -> None:
    """Apaga a conta e tudo o que ela guardou."""
    sessao.delete(conta)
    sessao.commit()
    resposta.delete_cookie(NOME_DO_COOKIE)

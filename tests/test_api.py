import os
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from api.banco import Acesso, Base, Candidatura, Conta, abrir_sessao
from api.principal import app

ENDERECO = os.environ.get("TESTE_DATABASE_URL")
pytestmark = pytest.mark.skipif(not ENDERECO, reason="Defina TESTE_DATABASE_URL com um PostgreSQL só para testes")

ANA = {"email": "ana@exemplo.com", "senha": "senha-de-teste-1"}
BIA = {"email": "bia@exemplo.com", "senha": "senha-de-teste-2"}
VAGA = {"titulo": "Estágio em back-end", "link": "https://exemplo.com/1", "compatibilidade": 70, "faltando": ["Docker"]}


@pytest.fixture
def motor():
    motor = create_engine(ENDERECO)
    Base.metadata.drop_all(motor)
    Base.metadata.create_all(motor)
    yield motor
    Base.metadata.drop_all(motor)
    motor.dispose()


@pytest.fixture
def abrir(motor):
    """Cada chamada devolve um navegador novo, com os próprios cookies."""
    def sessao_de_teste():
        with Session(motor) as sessao:
            yield sessao

    app.dependency_overrides[abrir_sessao] = sessao_de_teste
    yield lambda: TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def ana(abrir):
    cliente = abrir()
    assert cliente.post("/api/conta", json=ANA).status_code == 201
    return cliente


def test_compara_varias_vagas_sem_conta(abrir):
    corpo = {"curriculo": "Python e Git", "vagas": ["Python, Git, SQL, AWS", "Java"]}
    resposta = abrir().post("/api/comparacoes", json=corpo)
    assert [r["compatibilidade"] for r in resposta.json()] == [50, None]


@pytest.mark.parametrize("corpo", [
    {}, {"curriculo": " ", "vagas": ["Python"]}, {"curriculo": "Python", "vagas": []},
    {"curriculo": "a" * 20_001, "vagas": ["Python"]},
])
def test_recusa_comparacao_invalida(abrir, corpo):
    assert abrir().post("/api/comparacoes", json=corpo).status_code == 422


def test_entra_sai_e_volta(ana, abrir):
    assert ana.get("/api/conta").json() == {"email": ANA["email"]}
    codigo = ana.cookies["acesso"]
    assert ana.delete("/api/acesso").status_code == 204
    assert ana.get("/api/conta").status_code == 401
    assert abrir().get("/api/conta", headers={"Cookie": f"acesso={codigo}"}).status_code == 401
    assert ana.post("/api/acesso", json=ANA | {"email": " ANA@exemplo.com "}).status_code == 200
    assert ana.get("/api/conta").status_code == 200


def test_cookie_protegido(abrir):
    cookie = abrir().post("/api/conta", json=ANA).headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie


def test_banco_nao_guarda_senha_nem_codigo(ana, motor):
    with Session(motor) as sessao:
        assert ANA["senha"] not in sessao.scalar(select(Conta.senha))
        assert sessao.scalar(select(Acesso.codigo)) != ana.cookies["acesso"]


def test_acesso_vence(ana, motor):
    with Session(motor) as sessao:
        sessao.execute(update(Acesso).values(expira_em=datetime.now(UTC) - timedelta(seconds=1)))
        sessao.commit()
    assert ana.get("/api/conta").status_code == 401


def test_email_repetido_e_senha_curta(ana, abrir):
    assert abrir().post("/api/conta", json=ANA).status_code == 409
    assert abrir().post("/api/conta", json=BIA | {"senha": "curta"}).status_code == 422


def test_erro_igual_para_email_ou_senha_errados(ana, abrir):
    senha = abrir().post("/api/acesso", json=ANA | {"senha": "senha-errada-1"})
    email = abrir().post("/api/acesso", json=BIA)
    assert senha.status_code == email.status_code == 401
    assert senha.json() == email.json()


def test_bloqueia_depois_de_cinco_falhas(ana, abrir):
    outro = abrir()
    for _ in range(5):
        assert outro.post("/api/acesso", json=ANA | {"senha": "senha-errada-1"}).status_code == 401
    assert outro.post("/api/acesso", json=ANA).status_code == 429


def test_ciclo_da_candidatura(ana):
    criada = ana.post("/api/candidaturas", json=VAGA).json()
    assert criada["situacao"] == "salva"
    assert ana.post("/api/candidaturas", json=VAGA).status_code == 409
    endereco = f"/api/candidaturas/{criada['id']}"
    assert ana.patch(endereco, json={"situacao": "enviada"}).json()["situacao"] == "enviada"
    assert ana.patch(endereco, json={"situacao": "inventada"}).status_code == 422
    assert [c["situacao"] for c in ana.get("/api/candidaturas").json()] == ["enviada"]
    assert ana.delete(endereco).status_code == 204
    assert ana.get("/api/candidaturas").json() == []


def test_uma_conta_nao_mexe_na_outra(ana, abrir):
    numero = ana.post("/api/candidaturas", json=VAGA).json()["id"]
    bia = abrir()
    bia.post("/api/conta", json=BIA)
    assert bia.get("/api/candidaturas").json() == []
    assert bia.patch(f"/api/candidaturas/{numero}", json={"situacao": "oferta"}).status_code == 404
    assert bia.delete(f"/api/candidaturas/{numero}").status_code == 404
    assert bia.post("/api/candidaturas", json=VAGA).status_code == 201


def test_candidaturas_exigem_conta(abrir):
    assert abrir().get("/api/candidaturas").status_code == 401
    assert abrir().post("/api/candidaturas", json=VAGA).status_code == 401


def test_recusa_link_perigoso(ana):
    assert ana.post("/api/candidaturas", json=VAGA | {"link": "javascript:alert(1)"}).status_code == 422


def test_apagar_conta_leva_tudo(ana, motor):
    ana.post("/api/candidaturas", json=VAGA)
    assert ana.delete("/api/conta").status_code == 204
    with Session(motor) as sessao:
        assert all(sessao.scalar(select(tabela)) is None for tabela in (Conta, Acesso, Candidatura))


def test_saude(abrir):
    assert abrir().get("/api/saude").json() == {"situacao": "ok"}

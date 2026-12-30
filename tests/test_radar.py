import pytest

from radar import comparar
from radar.curriculo import ler_curriculo
from radar.habilidades import encontrar
from radar.vaga import ler_vaga


def nomes(texto):
    return [citacao.nome for citacao in encontrar(texto)]


def pedidas(texto):
    return {" ou ".join(requisito.opcoes): requisito.obrigatorio for requisito in ler_vaga(texto).requisitos}


@pytest.mark.parametrize(("texto", "esperado"), [
    ("Java e JavaScript", ["Java", "JavaScript"]),
    ("SQL Server, PostgreSQL e SQL", ["SQL Server", "PostgreSQL", "SQL"]),
    ("React Native", ["React Native"]),
    ("C#, C++ e .NET", ["C#", "C++", ".NET"]),
    ("Python, C e Go", ["Python", "C", "Go"]),
    ("INTEGRAÇÃO CONTÍNUA", ["CI/CD"]),
    ("Plano B e C.", ["C"]),  # limite conhecido: sem contexto, a letra parece a linguagem
])
def test_encontra_habilidades(texto, esperado):
    assert nomes(texto) == esperado


@pytest.mark.parametrize("texto", [
    "Classe C", "Salário de R$ 2.000", "Let's Go to market", "escalabilidade", "the rest of the team",
    "solid experience", "https://site.com/vaga?utm_source=github", "GitHub Copilot",
])
def test_nao_confunde_palavras_comuns(texto):
    assert nomes(texto) == []


def test_posicoes_apontam_para_o_texto_original():
    texto = "Integração contínua 🚀 com Dóckêr"
    assert [texto[c.inicio:c.fim] for c in encontrar(texto)] == ["Integração contínua", "Dóckêr"]


def test_separa_obrigatorio_de_diferencial():
    vaga = (
        "Sobre a empresa\nUsamos Oracle.\n\nRequisitos:\n- Python\n\n"
        "Diferenciais:\n- Docker\n\nTecnologias\nPython, Docker"
    )
    assert pedidas(vaga) == {"Python": True, "Docker": False}


def test_diferencial_na_mesma_frase():
    assert pedidas("Requisitos:\n- Git\n- AWS será um diferencial") == {"Git": True, "AWS": False}


def test_alternativas_viram_um_so_requisito():
    assert pedidas("- Python, Java ou Node.js") == {"Python ou Java ou Node.js": True}
    assert pedidas("- FastAPI, Celery, Docker ou AWS") == {"FastAPI ou Docker ou AWS": True}
    assert pedidas("- Python e Java") == {"Python": True, "Java": True}


def test_alternativa_some_quando_uma_ja_e_exigida():
    assert pedidas("Requisitos:\n- Python ou Java\n- Python avançado") == {"Python": True}


def test_dados_gerais_da_vaga():
    vaga = ler_vaga("Pessoa júnior ou pleno\nHíbrido, com 2 dias no presencial\n2 a 3 anos de experiência")
    assert vaga.niveis == ["Júnior", "Pleno"]
    assert vaga.modalidades == ["Híbrido"]
    assert vaga.anos_de_experiencia == 2


def test_nivel_do_titulo_vale_mais():
    assert ler_vaga("Estágio em dados\nVocê terá apoio de uma pessoa sênior").niveis == ["Estágio"]
    assert ler_vaga("Pessoa desenvolvedora\nNível: pleno").niveis == ["Pleno"]


def test_curriculo_separa_estudo_e_negacao():
    lido = ler_curriculo("Projetos com Python.\nEstudando:\n- Docker\n- Python\n\nNão tenho experiência com AWS.")
    assert lido.usadas == {"Python"}
    assert lido.estudando == {"Docker"}


def test_uma_habilidade_comprova_outra():
    itens = {item.nome: item for item in comparar("Python, SQL, API REST", "API com FastAPI e PostgreSQL").itens}
    assert {item.situacao for item in itens.values()} == {"atende"}
    assert "FastAPI" in itens["Python"].motivo


def test_nota_pesa_mais_o_obrigatorio():
    vaga = "Requisitos:\n- Python\n- Git\nDiferenciais:\n- Docker\n- AWS"
    assert comparar(vaga, "Python e Git").compatibilidade == 75
    assert comparar(vaga, "Docker e AWS").compatibilidade == 25
    assert comparar(vaga, "Python, Git, Docker, AWS").compatibilidade == 100
    assert comparar(vaga, "Culinária").compatibilidade == 0


def test_parecida_e_estudando_valem_metade():
    resultado = comparar("PostgreSQL\nDocker\nGit\nAWS", "MySQL e GitHub.\nEstou estudando Docker.")
    assert {item.nome: item.situacao for item in resultado.itens} == {
        "PostgreSQL": "parecida", "Docker": "estudando", "Git": "atende", "AWS": "falta",
    }
    assert resultado.compatibilidade == 50


@pytest.mark.parametrize(("curriculo", "situacao"), [
    ("Inglês intermediário", "parecida"), ("Inglês fluente", "atende"), ("Inglês", "parecida"), ("Python", "falta"),
])
def test_nivel_de_ingles(curriculo, situacao):
    assert comparar("Inglês avançado", curriculo).itens[0].situacao == situacao


def test_sem_nota_quando_reconhece_pouco():
    resultado = comparar("Vaga para cozinheiro com Git", "Git")
    assert resultado.compatibilidade is None
    assert "poucas habilidades" in resultado.avisos[-1]


def test_avisa_sobre_nivel_e_experiencia():
    avisos = " ".join(comparar("Pessoa sênior, 5+ anos de experiência em Python, Git e SQL", "Python").avisos)
    assert "5 anos" in avisos and "sênior" in avisos


def test_texto_enorme_responde_rapido():
    comparar("Python, " * 5_000, "c " * 20_000)

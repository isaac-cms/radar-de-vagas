"""Catálogo de habilidades: como cada uma aparece escrita e com quais se parece."""

import re
from dataclasses import dataclass

from .texto import sem_acentos

# Nome da habilidade: formas de escrever, já sem acentos e em minúsculas.
CATALOGO = {
    "Linguagens": {
        "Python": r"python",
        "Java": r"java(?! ?script)(?:\s?\d+)?",
        "JavaScript": r"java ?script|js|es6",
        "TypeScript": r"type ?script|ts",
        "C#": r"c#|c ?sharp",
        "C++": r"c\+\+",
        "PHP": r"php",
        "Ruby": r"ruby(?: on rails)?",
        "Go": r"golang",
        "Kotlin": r"kotlin",
        "Swift": r"swift",
        "Rust": r"rust",
        "Scala": r"scala",
        "Elixir": r"elixir",
        "Delphi": r"delphi",
        "SQL": r"sql",
        "HTML": r"html ?5?",
        "CSS": r"css ?3?",
    },
    "Back-end": {
        "FastAPI": r"fast ?api",
        "Django": r"django(?: rest framework)?",
        "Flask": r"flask",
        "Node.js": r"node(?:\.?js)?",
        "Express": r"express(?:\.?js)",
        "NestJS": r"nest(?:\.?js)",
        "Spring": r"spring(?: ?boot| framework| cloud| mvc| data)?",
        ".NET": r"(?:asp)?\.net(?: ?core| framework)?|dotnet",
        "Quarkus": r"quarkus",
        "Pydantic": r"pydantic",
        "Laravel": r"laravel",
        "API REST": r"apis? rest(?:ful)?|rest(?:ful)? apis?|restful",
        "GraphQL": r"graphql",
        "Microsserviços": r"micros?s?ervicos?|microservices?",
        "SQLAlchemy": r"sqlalchemy",
        "Hibernate": r"hibernate|jpa",
    },
    "Front-end": {
        "React": r"react(?:\.?js)?(?! ?native| to )",
        "React Native": r"react ?native",
        "Angular": r"angular(?:\.?js)?",
        "Vue": r"vue(?:\.?js)?",
        "Next.js": r"next\.?js",
        "Flutter": r"flutter",
        "Tailwind": r"tailwind(?:css| css)?",
        "Bootstrap": r"bootstrap",
    },
    "Banco de dados": {
        "PostgreSQL": r"postgres(?:ql)?",
        "MySQL": r"my ?sql",
        "MariaDB": r"maria ?db",
        "SQL Server": r"sql ?server|mssql",
        "Oracle": r"oracle(?! cloud)",
        "SQLite": r"sqlite",
        "MongoDB": r"mongo(?: ?db)?",
        "DynamoDB": r"dynamo ?db",
        "Redis": r"redis",
        "Elasticsearch": r"elastic ?search",
        "Firebase": r"firebase|firestore",
    },
    "Dados e IA": {
        "Machine learning": r"machine learning|aprendizado de maquina",
        "LLM": r"llms?|modelos? de linguagem|ia generativa|generative ai|gen ?ai|openai",
        "RAG": r"rag",
        "Agentes de IA": r"agentes? (?:de ia|inteligentes?|autonomos?)|ai agents?",
        "Engenharia de prompt": r"prompt engineering|engenharia de prompts?",
        "Function calling": r"function calling|tool calling",
        "MCP": r"mcp|model context protocol",
        "LangChain": r"lang ?chain",
        "LangGraph": r"lang ?graph",
        "LangSmith": r"lang ?smith",
        "LlamaIndex": r"llama ?index",
        "scikit-learn": r"scikit-?learn|sklearn",
        "TensorFlow": r"tensorflow",
        "PyTorch": r"pytorch",
        "Pandas": r"pandas",
        "NumPy": r"numpy",
        "Spark": r"(?:apache |py)?spark",
        "Airflow": r"airflow",
        "Power BI": r"power ?bi",
        "Processamento de linguagem natural": r"nlp|pln|processamento de linguagem natural",
        "Visão computacional": r"visao computacional|computer vision|opencv",
        "Banco vetorial": r"bancos? (?:de dados )?vetoria(?:l|is)|vector (?:db|databases?|stores?)|pgvector|pinecone",
    },
    "Nuvem e entrega": {
        "AWS": r"aws|amazon web services",
        "Azure": r"azure(?! devops)",
        "Google Cloud": r"google cloud(?: platform)?|gcp",
        "Docker": r"docker(?: compose)?",
        "Kubernetes": r"kubernetes|k8s",
        "Terraform": r"terraform",
        "Linux": r"linux",
        "CI/CD": r"ci ?/ ?cd|integracao continua|continuous integration",
        "GitHub Actions": r"github actions",
        "GitLab CI": r"gitlab[ -]ci(?:/cd)?",
        "Jenkins": r"jenkins",
        "Azure DevOps": r"azure devops",
        "RabbitMQ": r"rabbit ?mq",
        "Kafka": r"kafka",
        "SQS": r"sqs",
        "Mensageria": r"mensageria|filas?|message (?:queues?|brokers?)|event[- ]driven|orientad[ao]s? a eventos",
    },
    "Práticas": {
        "Git": r"git",
        "GitHub": r"github(?! actions| copilot)",
        "GitLab": r"gitlab(?![ -]ci)",
        "Testes automatizados": r"testes? (?:automatizados?|unitarios?|de integracao|e2e)|unit tests?|tdd",
        "pytest": r"pytest",
        "JUnit": r"junit",
        "Jest": r"jest",
        "Métodos ágeis": r"scrum|kanban|metodos? agei?s|metodologias? agei?s|agile",
        "Orientação a objetos": r"orientacao a objetos?|orientada a objetos?|poo|oop",
        "SOLID": r"principios solid",
        "DDD": r"ddd|domain[- ]driven design",
        "Observabilidade": r"observabilidade|observability|open ?telemetry|prometheus|grafana|datadog",
        "SonarQube": r"sonar(?:qube)?",
        "Clean code": r"clean code|codigo limpo",
        "Arquitetura limpa": r"clean architecture|arquitetura limpa|arquitetura hexagonal",
    },
    "Idiomas": {
        "Inglês": r"ingles|english",
        "Espanhol": r"espanhol|spanish",
    },
}

# Quem conhece uma do grupo aprende a outra mais rápido. Não é a mesma coisa que saber.
PARECIDAS = [
    {"PostgreSQL", "MySQL", "MariaDB", "SQL Server", "Oracle", "SQLite"},
    {"MongoDB", "DynamoDB", "Firebase"},
    {"FastAPI", "Django", "Flask"},
    {"Express", "NestJS"},
    {"Spring", "Quarkus"},
    {"JavaScript", "TypeScript"},
    {"React", "Angular", "Vue"},
    {"React Native", "Flutter"},
    {"AWS", "Azure", "Google Cloud"},
    {"RabbitMQ", "Kafka", "SQS"},
    {"GitHub Actions", "GitLab CI", "Jenkins", "Azure DevOps"},
    {"GitHub", "GitLab"},
    {"LangChain", "LangGraph", "LlamaIndex"},
    {"TensorFlow", "PyTorch"},
    {"pytest", "JUnit", "Jest"},
]

# Usar a primeira só é possível conhecendo as seguintes.
COMPROVA = {
    "FastAPI": {"Python", "API REST"},
    "Django": {"Python"},
    "Flask": {"Python"},
    "Pydantic": {"Python"},
    "Quarkus": {"Java"},
    "RabbitMQ": {"Mensageria"},
    "Kafka": {"Mensageria"},
    "SQS": {"Mensageria"},
    "SQLAlchemy": {"Python", "SQL"},
    "scikit-learn": {"Python", "Machine learning"},
    "Pandas": {"Python"},
    "pytest": {"Python", "Testes automatizados"},
    "Spring": {"Java"},
    "JUnit": {"Java", "Testes automatizados"},
    "Jest": {"JavaScript", "Testes automatizados"},
    "Laravel": {"PHP"},
    "Node.js": {"JavaScript"},
    "Express": {"JavaScript", "Node.js"},
    "NestJS": {"TypeScript", "Node.js"},
    "React": {"JavaScript"},
    "Next.js": {"React", "JavaScript"},
    "Vue": {"JavaScript"},
    "Angular": {"TypeScript"},
    "PostgreSQL": {"SQL"},
    "MySQL": {"SQL"},
    "MariaDB": {"SQL"},
    "SQL Server": {"SQL"},
    "SQLite": {"SQL"},
    "GitHub": {"Git"},
    "GitLab": {"Git"},
    "GitHub Actions": {"CI/CD"},
    "GitLab CI": {"CI/CD"},
    "Jenkins": {"CI/CD"},
    "Function calling": {"LLM"},
    "RAG": {"LLM"},
    "LangChain": {"LLM"},
    "LangGraph": {"LLM"},
}

AREA = {nome: area for area, itens in CATALOGO.items() for nome in itens}

LINK = re.compile(r"https?://[^\s)>\"]+")
ANTES, DEPOIS = r"(?<![\w+#.@])", r"(?![\w+#@]|\.\w|-\w)"

PADROES = {
    nome: re.compile(rf"{ANTES}(?:{formas}){DEPOIS}")
    for itens in CATALOGO.values()
    for nome, formas in itens.items()
}

# "C", "R" e "Go" também são letras e palavras comuns. Só valem com maiúscula e dentro de uma lista.
ANTES_DE_CURTA = r"(?:(?<=[,/;(|•] )|(?<=[,/(|])|(?<= e )|(?<= ou )|(?<= or )|(?<=[Ll]inguagem ))"
CURTAS = {
    nome: re.compile(rf"{ANTES_DE_CURTA}{nome}(?![\w+#$&-])|(?<![\w+#.@$&-]){nome}(?= ?[,/|)])")
    for nome in ("C", "R", "Go")
}
# Em inglês, "rest" e "solid" são palavras comuns; como tecnologia, aparecem em maiúsculas.
CURTAS |= {
    "API REST": re.compile(rf"{ANTES}REST{DEPOIS}"),
    "SOLID": re.compile(rf"{ANTES}SOLID{DEPOIS}"),
}
AREA |= {"C": "Linguagens", "R": "Linguagens"}


@dataclass(frozen=True)
class Citacao:
    """Um lugar do texto em que a habilidade aparece."""

    nome: str
    inicio: int
    fim: int


def encontrar(texto: str) -> list[Citacao]:
    """Acha as habilidades do catálogo, na ordem em que aparecem."""
    # Links viram espaços: "?utm_source=github" não quer dizer que a vaga pede GitHub.
    texto = LINK.sub(lambda link: " " * len(link.group()), texto)
    simples = sem_acentos(texto)
    achados = [
        Citacao(nome, achado.start(), achado.end())
        for padroes, onde in ((PADROES, simples), (CURTAS, texto))
        for nome, padrao in padroes.items()
        for achado in padrao.finditer(onde)
    ]
    # Quando dois nomes disputam o mesmo trecho, vale o mais longo: "SQL Server" vence "SQL".
    achados.sort(key=lambda citacao: (citacao.inicio - citacao.fim, citacao.inicio))
    aceitos: list[Citacao] = []
    for citacao in achados:
        if all(citacao.fim <= outra.inicio or citacao.inicio >= outra.fim for outra in aceitos):
            aceitos.append(citacao)
    return sorted(aceitos, key=lambda citacao: citacao.inicio)


def parecidas_com(nome: str) -> set[str]:
    return set().union(*(grupo for grupo in PARECIDAS if nome in grupo)) - {nome}

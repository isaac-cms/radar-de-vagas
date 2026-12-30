# Radar de vagas

[![testes](https://github.com/isaac-cms/radar-de-vagas/actions/workflows/testes.yml/badge.svg)](https://github.com/isaac-cms/radar-de-vagas/actions/workflows/testes.yml)

Compara um currículo com vagas de tecnologia abertas agora, ordena pela compatibilidade e mostra o que falta em cada uma.

🔗 **Usar agora:** https://isaac-cms.github.io/radar-de-vagas/

## O que faz

- Busca vagas abertas nos repositórios públicos [backend-br/vagas](https://github.com/backend-br/vagas) e [frontendbr/vagas](https://github.com/frontendbr/vagas).
- Separa o que a vaga exige do que é diferencial e entende alternativas, como "Python, Java ou Node.js".
- Explica cada ponto da nota: o que você atende, o que está quase lá e o que falta.
- Mostra quais habilidades mais faltam no conjunto das vagas.
- Compara vagas coladas de outros sites e acompanha as candidaturas.

## Duas versões, a mesma página

| | Pública | Completa |
| --- | --- | --- |
| Onde roda | Navegador, no GitHub Pages | Servidor, com Docker |
| Comparação | O pacote `radar` em Python, com Pyodide | O mesmo pacote, pela API |
| Candidaturas | Neste navegador | Conta com login e PostgreSQL |

`pagina/navegador.js` e `pagina/servidor.js` têm as mesmas funções. A página escolhe um deles e não precisa saber qual está usando.

```text
radar/       leitura da vaga, do currículo e cálculo da nota (Python puro)
api/         contas, login, candidaturas e comparação (FastAPI)
migracoes/   histórico das tabelas (Alembic)
pagina/      interface, sem framework
tests/       testes do motor e da API
```

## Como a nota é calculada

Requisito exigido tem peso 3; diferencial, peso 1. Cada um vale:

| Situação | Valor | Exemplo |
| --- | --- | --- |
| Atende | 1 | A habilidade está no currículo, ou outra a comprova: FastAPI comprova Python |
| Estudando ou parecida | 0,5 | O currículo diz "estudando Docker", ou tem MySQL e a vaga pede PostgreSQL |
| Falta | 0 | Não aparece no currículo |

Com menos de quatro requisitos reconhecidos, não há nota. Os pesos são uma escolha minha, não foram calibrados com resultados de seleções reais.

## Resultados

Testei o reconhecimento de tecnologias em anúncios reais do backend-br/vagas, em dezembro de 2026. Usei os 100 anúncios mais recentes para ajustar o programa e mais 300, de outras páginas, para medir.

| Medida | Resultado |
| --- | --- |
| Etiquetas de tecnologia encontradas, em 283 anúncios fora do ajuste | 1.371 de 1.429 (96%) |
| Trechos apontados que estavam corretos, em 100 sorteados e conferidos à mão | 99 de 100 |

As etiquetas são as que os anúncios têm no GitHub. Essa medida cobre o reconhecimento das tecnologias, não a nota nem a separação entre exigido e diferencial, que só têm testes com exemplos escritos.

## Segurança

- Senhas protegidas com scrypt e sal próprio, nos parâmetros sugeridos pela OWASP.
- O login usa um código aleatório em cookie `HttpOnly` e `SameSite=Strict`. O banco guarda só o resumo desse código.
- Cinco senhas erradas bloqueiam a conta por cinco minutos, e o erro não revela se o e-mail existe.
- Cada consulta de candidatura filtra pela conta. Um teste tenta mexer na vaga de outra pessoa e recebe 404.
- O currículo nunca é gravado no servidor.

## Rodar a versão completa

```bash
docker compose up --build
```

Abra http://localhost:8000. A documentação da API fica em http://localhost:8000/docs.

Para publicar com HTTPS, defina `COOKIE_SEGURO=sim` e uma `SENHA_DO_BANCO` própria.

## Testes

```bash
pip install -r requirements-dev.txt
docker compose up -d banco
docker compose exec banco createdb -U radar teste
TESTE_DATABASE_URL=postgresql+psycopg://radar:somente-local@localhost:5432/teste python -m pytest
```

Sem `TESTE_DATABASE_URL`, rodam só os testes do motor. No GitHub, rodam todos, com PostgreSQL, e a imagem Docker também é conferida.

## Limites

- O programa reconhece as tecnologias do catálogo em `radar/habilidades.py`. O que não está lá é ignorado.
- Tempo de experiência, formação e comportamento não entram na nota. Quando a vaga cita anos de experiência, aparece um aviso.
- Textos sem títulos de seção tratam tudo como exigido.
- O GitHub aceita 60 buscas por hora sem login, por isso a lista de vagas fica guardada por 15 minutos.
- A versão completa ainda não tem confirmação de e-mail nem recuperação de senha.

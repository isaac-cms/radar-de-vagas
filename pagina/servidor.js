// Versão completa: usa a API, com conta e PostgreSQL. Tem as mesmas funções de navegador.js.

async function pedir(metodo, caminho, corpo) {
  const resposta = await fetch(`api/${caminho}`, {
    method: metodo,
    headers: corpo && { 'Content-Type': 'application/json' },
    body: corpo && JSON.stringify(corpo),
  });
  if (resposta.status === 204) return null;
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) {
    const mensagem = typeof dados.detail === 'string' ? dados.detail : 'Confira os dados e tente de novo.';
    throw Object.assign(new Error(mensagem), { codigo: resposta.status });
  }
  return dados;
}

export const exigeConta = true;
export const comparar = (curriculo, vagas) => pedir('POST', 'comparacoes', { curriculo, vagas });
export const listar = () => pedir('GET', 'candidaturas');
export const criar = (nova) => pedir('POST', 'candidaturas', nova);
export const mudar = (id, situacao) => pedir('PATCH', `candidaturas/${id}`, { situacao });
export const remover = (id) => pedir('DELETE', `candidaturas/${id}`);
export const verConta = () => pedir('GET', 'conta');
export const entrar = (dados) => pedir('POST', 'acesso', dados);
export const criarConta = (dados) => pedir('POST', 'conta', dados);
export const sair = () => pedir('DELETE', 'acesso');

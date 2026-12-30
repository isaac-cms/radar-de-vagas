// Versão pública: tudo acontece e fica guardado no aparelho da pessoa.

const trabalhador = new Worker(new URL('trabalhador.js', import.meta.url), { type: 'module' });
const pedidos = new Map();
let ultimo = 0;

trabalhador.onmessage = ({ data: { numero, resultado, erro } }) => {
  const { resolve, reject } = pedidos.get(numero);
  pedidos.delete(numero);
  if (erro) reject(new Error(erro));
  else resolve(resultado);
};
trabalhador.onerror = () => {
  for (const { reject } of pedidos.values()) reject(new Error('O programa não carregou.'));
  pedidos.clear();
};

const CHAVE = 'radar:candidaturas';
const ler = () => {
  try { return JSON.parse(localStorage.getItem(CHAVE)) ?? []; } catch { return []; }
};
const gravar = (lista) => {
  try { localStorage.setItem(CHAVE, JSON.stringify(lista)); } catch {
    throw new Error('O navegador não deixou salvar. Verifique se está em janela anônima.');
  }
};

export const exigeConta = false;

export function comparar(curriculo, vagas) {
  return new Promise((resolve, reject) => {
    ultimo += 1;
    pedidos.set(ultimo, { resolve, reject });
    trabalhador.postMessage({ numero: ultimo, curriculo, vagas });
  });
}

export async function listar() {
  return ler();
}

export async function criar(nova) {
  const lista = ler();
  if (nova.link && lista.some(({ link }) => link === nova.link)) throw new Error('Você já acompanha essa vaga.');
  gravar([{ ...nova, id: crypto.randomUUID(), situacao: 'salva', criada_em: new Date().toISOString() }, ...lista]);
}

export async function mudar(id, situacao) {
  gravar(ler().map((item) => (item.id === id ? { ...item, situacao } : item)));
}

export async function remover(id) {
  gravar(ler().filter((item) => item.id !== id));
}

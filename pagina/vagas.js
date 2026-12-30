// Busca anúncios abertos nos repositórios públicos de vagas do GitHub.

const REPOSITORIOS = ['backend-br/vagas', 'frontendbr/vagas'];
const CHAVE = 'radar:vagas';
const VALIDADE = 15 * 60 * 1000; // o GitHub aceita 60 pedidos por hora sem login
const IDADE_MAXIMA = 120 * 24 * 60 * 60 * 1000;
const TAMANHO_MINIMO = 400; // anúncios encerrados costumam ter o texto apagado
const TAMANHO_MAXIMO = 20_000;

const ETIQUETAS = {
  'Estagiário': 'Estágio', 'Estágio': 'Estágio', 'Júnior': 'Júnior', 'Pleno': 'Pleno', 'Sênior': 'Sênior', 'Especialista': 'Sênior',
};
const MODALIDADES = ['Remoto', 'Híbrido', 'Presencial'];

function lerAnuncio({ title, body, labels, html_url: link, created_at: data }) {
  const etiquetas = labels.map(({ name }) => name);
  return {
    titulo: title.trim(),
    texto: `${title}\n${body}`.slice(0, TAMANHO_MAXIMO),
    link,
    data,
    niveis: [...new Set(etiquetas.map((nome) => ETIQUETAS[nome]).filter(Boolean))],
    modalidades: MODALIDADES.filter((nome) => etiquetas.includes(nome)),
  };
}

function valeMostrar({ pull_request: codigo, title, body, created_at: data }) {
  return !codigo && (body ?? '').length >= TAMANHO_MINIMO && !/encerrad|^aten[cç][aã]o/i.test(title)
    && Date.now() - new Date(data) < IDADE_MAXIMA;
}

async function buscarNoGitHub() {
  const respostas = await Promise.allSettled(REPOSITORIOS.map(async (repositorio) => {
    const resposta = await fetch(`https://api.github.com/repos/${repositorio}/issues?state=open&per_page=100`);
    if (!resposta.ok) throw new Error(`GitHub respondeu ${resposta.status}`);
    return resposta.json();
  }));
  const anuncios = respostas.flatMap(({ value }) => value ?? []);
  if (respostas.every(({ status }) => status === 'rejected')) throw new Error('O GitHub não respondeu.');

  // A mesma vaga pode estar nos dois repositórios.
  const porTitulo = new Map();
  for (const anuncio of anuncios.filter(valeMostrar).map(lerAnuncio)) {
    const chave = anuncio.titulo.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ');
    if (!porTitulo.has(chave)) porTitulo.set(chave, anuncio);
  }
  return [...porTitulo.values()];
}

export async function buscarVagas() {
  try {
    const { hora, vagas } = JSON.parse(sessionStorage.getItem(CHAVE));
    if (Date.now() - hora < VALIDADE) return vagas;
  } catch { /* sem cópia guardada */ }

  const vagas = await buscarNoGitHub();
  try { sessionStorage.setItem(CHAVE, JSON.stringify({ hora: Date.now(), vagas })); } catch { /* segue sem guardar */ }
  return vagas;
}

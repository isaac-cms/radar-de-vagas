import { buscarVagas } from './vagas.js';

const naVersaoPublica = location.hostname.endsWith('.github.io');
const dados = await import(naVersaoPublica ? './navegador.js' : './servidor.js');

const EXEMPLO = `Exemplo fictício. Apague e cole o seu.

Estudante de Análise e Desenvolvimento de Sistemas, em busca de estágio.
Projetos: API em Python com FastAPI e SQLite, com testes em pytest.
Site em JavaScript, HTML e CSS. Uso Git e GitHub.
Estudando: Docker, PostgreSQL
Inglês intermediário`;

const SITUACOES = { salva: 'Quero me candidatar', enviada: 'Candidatura enviada', entrevista: 'Em entrevista', oferta: 'Recebi oferta', encerrada: 'Encerrada' };
const GRUPOS = [
  { titulo: 'Falta', classe: 'falta', situacoes: ['falta'] },
  { titulo: 'Quase lá', classe: 'metade', situacoes: ['estudando', 'parecida'] },
  { titulo: 'Você atende', classe: 'atende', situacoes: ['atende'] },
];
const CHAVE_DO_CURRICULO = 'radar:curriculo';

const pegar = (id) => document.getElementById(id);
const curriculo = pegar('curriculo');
const botao = pegar('comparar');

let vagas = [];
let acompanhadas = [];

function criar(etiqueta, { classe, texto, ...propriedades } = {}, ...filhos) {
  const elemento = document.createElement(etiqueta);
  if (classe) elemento.className = classe;
  if (texto !== undefined) elemento.textContent = texto;
  Object.assign(elemento, propriedades);
  elemento.append(...filhos);
  return elemento;
}

let relogio;
function avisar(texto) {
  pegar('recado').textContent = texto;
  clearTimeout(relogio);
  relogio = setTimeout(() => { pegar('recado').textContent = ''; }, 5000);
}

/* ---------- Vagas ---------- */

const mesmaVaga = (a, b) => (a.link || b.link ? a.link === b.link : a.titulo === b.titulo);
const niveisDe = ({ niveis, resultado }) => (niveis.length ? niveis : resultado.niveis);
const modalidadesDe = ({ modalidades, resultado }) => (modalidades.length ? modalidades : resultado.modalidades);

function combinaComFiltros(vaga) {
  const nivel = pegar('filtro-nivel').value;
  const modalidade = pegar('filtro-modalidade').value;
  const aceitos = nivel === 'inicio' ? ['Estágio', 'Júnior'] : [nivel];
  return (!nivel || niveisDe(vaga).some((nome) => aceitos.includes(nome)))
    && (!modalidade || modalidadesDe(vaga).includes(modalidade));
}

function criarGrupo({ titulo, classe, situacoes }, itens) {
  const doGrupo = itens.filter(({ situacao }) => situacoes.includes(situacao));
  if (!doGrupo.length) return '';
  const lista = doGrupo.map(({ nome, motivo, obrigatorio }) => criar('li', {},
    criar('strong', { texto: obrigatorio ? nome : `${nome} (diferencial)` }), criar('span', { texto: motivo })));
  return criar('div', { classe: `grupo--${classe}` }, criar('h4', { texto: `${titulo}: ${doGrupo.length}` }), criar('ul', {}, ...lista));
}

function criarVaga(vaga, aberta = false) {
  const { titulo, link, data, resultado } = vaga;
  const { compatibilidade, itens, avisos } = resultado;
  const partes = [niveisDe(vaga).join(' ou '), modalidadesDe(vaga).join(' ou '), data && new Date(data).toLocaleDateString('pt-BR'),
    itens.length && `${itens.length} ${itens.length === 1 ? 'requisito lido' : 'requisitos lidos'}`];
  const semNota = compatibilidade === null;

  const resumo = criar('summary', {},
    criar('p', { classe: 'nota', texto: semNota ? '?' : `${compatibilidade}%` }, criar('small', { texto: semNota ? 'sem nota' : 'compatível' })),
    criar('div', {}, criar('h3', { texto: titulo }), criar('p', { classe: 'vaga__dados', texto: partes.filter(Boolean).join(', ') })),
    criar('span', { classe: 'abre' }));

  const acompanhar = criar('button', { classe: 'principal', type: 'button', texto: 'Acompanhar esta vaga' });
  acompanhar.addEventListener('click', () => {
    if (acompanhadas.some((item) => mesmaVaga(item, vaga))) pegar('acompanhamento').scrollIntoView();
    else acompanharVaga(vaga);
  });

  const detalhe = criar('div', { classe: 'vaga__detalhe' },
    avisos.length ? criar('div', { classe: 'avisos' }, ...avisos.map((texto) => criar('p', { texto }))) : '',
    criar('div', { classe: 'grupos' }, ...GRUPOS.map((grupo) => criarGrupo(grupo, itens))),
    criar('div', { classe: 'acoes' }, acompanhar,
      link ? criar('a', { href: link, target: '_blank', rel: 'noopener', texto: 'Ver o anúncio original' }) : ''));
  return criar('details', { classe: 'vaga', open: aberta }, resumo, detalhe);
}

function mostrarEstudo(visiveis) {
  const contagem = new Map();
  for (const { resultado } of visiveis) {
    for (const { nome, situacao } of resultado.itens) {
      if (situacao === 'falta' && !nome.includes(' ou ')) contagem.set(nome, (contagem.get(nome) ?? 0) + 1);
    }
  }
  const primeiras = [...contagem].filter(([, total]) => total > 1).sort((a, b) => b[1] - a[1]).slice(0, 6);
  pegar('estudo').hidden = !primeiras.length;
  pegar('lista-estudo').replaceChildren(...primeiras.map(([nome, total]) => criar('li', {},
    criar('strong', { texto: nome }), criar('span', { texto: `em ${total} vagas` }))));
}

function mostrarVagas() {
  const visiveis = vagas.filter((vaga) => vaga.resultado && combinaComFiltros(vaga))
    .sort((a, b) => (b.resultado.compatibilidade ?? -1) - (a.resultado.compatibilidade ?? -1));
  pegar('lista-vagas').replaceChildren(...visiveis.map((vaga, posicao) => criarVaga(vaga, vaga.colada || (!posicao && !naTelaPequena()))));
  pegar('situacao-vagas').textContent = visiveis.length
    ? `${visiveis.length} ${visiveis.length === 1 ? 'vaga' : 'vagas'}, da mais compatível para a menos compatível`
    : 'Nenhuma vaga com esses filtros agora. Tente outros filtros ou cole uma vaga.';
  mostrarEstudo(visiveis);
}

const naTelaPequena = () => matchMedia('(max-width: 860px)').matches;

async function compararTudo() {
  botao.disabled = true;
  botao.textContent = 'Comparando…';
  try {
    if (vagas.length) {
      const resultados = await dados.comparar(curriculo.value, vagas.map(({ texto }) => texto));
      vagas = vagas.map((vaga, posicao) => ({ ...vaga, resultado: resultados[posicao] }));
      mostrarVagas();
    }
    return true;
  } catch {
    pegar('situacao-vagas').textContent = 'Não consegui comparar agora. Verifique a internet e tente de novo.';
    return false;
  } finally {
    botao.disabled = false;
    botao.textContent = 'Ver compatibilidade';
  }
}

pegar('formulario-curriculo').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  try { localStorage.setItem(CHAVE_DO_CURRICULO, curriculo.value); } catch { /* segue sem guardar */ }
  if (await compararTudo()) pegar('vagas').scrollIntoView();
});

pegar('formulario-vaga').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  const titulo = pegar('nome-vaga').value.trim();
  const nova = { titulo, texto: `${titulo}\n${pegar('texto-vaga').value}`.slice(0, 20_000), link: null, data: null, niveis: [], modalidades: [], colada: true };
  const enviar = pegar('comparar-vaga');
  enviar.disabled = true;
  enviar.textContent = 'Comparando…';
  try {
    [nova.resultado] = await dados.comparar(curriculo.value, [nova.texto]);
  } catch {
    avisar('Não consegui comparar esta vaga. Tente de novo.');
    return;
  } finally {
    enviar.disabled = false;
    enviar.textContent = 'Comparar esta vaga';
  }
  vagas = [nova, ...vagas];
  pegar('filtro-nivel').value = '';
  pegar('filtro-modalidade').value = '';
  evento.target.reset();
  evento.target.parentElement.open = false;
  mostrarVagas();
  const cartao = [...document.querySelectorAll('.vaga')].find((item) => item.querySelector('h3').textContent === titulo);
  cartao.scrollIntoView({ block: 'center' });
  cartao.querySelector('summary').focus({ preventScroll: true });
});

pegar('filtro-nivel').addEventListener('change', mostrarVagas);
pegar('filtro-modalidade').addEventListener('change', mostrarVagas);

/* ---------- Acompanhamento ---------- */

async function acompanharVaga({ titulo, link, resultado }) {
  const faltando = resultado.itens.filter(({ situacao }) => situacao === 'falta').map(({ nome }) => nome);
  await executar(() => dados.criar({ titulo: titulo.slice(0, 300), link, compatibilidade: resultado.compatibilidade, faltando }), 'Vaga adicionada ao acompanhamento.');
}

async function executar(acao, recado) {
  try {
    await acao();
    await atualizarAcompanhadas();
    avisar(recado);
  } catch (erro) {
    if (erro.codigo === 401) pegar('janela-conta').showModal();
    else avisar(erro.message);
  }
}

function criarAcompanhada({ id, titulo, link, compatibilidade, faltando, situacao }) {
  const nome = link ? criar('a', { href: link, target: '_blank', rel: 'noopener', texto: titulo }) : titulo;
  const nota = compatibilidade === null ? 'Sem nota' : `${compatibilidade}% compatível`;
  const falta = faltando.length ? `. Falta: ${faltando.slice(0, 5).join(', ')}${faltando.length > 5 ? ` e mais ${faltando.length - 5}` : ''}` : '';

  const escolha = criar('select', {}, ...Object.entries(SITUACOES).map(([valor, texto]) => criar('option', { value: valor, texto })));
  escolha.value = situacao;
  escolha.setAttribute('aria-label', `Situação de ${titulo}`);
  escolha.addEventListener('change', () => executar(() => dados.mudar(id, escolha.value), 'Situação atualizada.'));

  const tirar = criar('button', { type: 'button', texto: 'Remover' });
  tirar.setAttribute('aria-label', `Remover ${titulo}`);
  tirar.addEventListener('click', async () => {
    await executar(() => dados.remover(id), 'Vaga removida.');
    pegar('titulo-acompanhamento').focus();
  });
  return criar('li', {}, criar('div', {}, criar('strong', {}, nome), criar('p', { classe: 'dados', texto: nota + falta })), escolha, tirar);
}

async function atualizarAcompanhadas() {
  try {
    acompanhadas = await dados.listar();
  } catch (erro) {
    if (erro.codigo !== 401) throw erro;
    acompanhadas = [];
  }
  pegar('lista-acompanhadas').replaceChildren(...acompanhadas.map(criarAcompanhada));
  pegar('total-acompanhadas').textContent = acompanhadas.length ? `(${acompanhadas.length})` : '';
  const onde = dados.exigeConta ? 'A lista fica na sua conta.' : 'A lista fica salva só neste navegador.';
  pegar('ajuda-acompanhamento').textContent = acompanhadas.length ? onde : `Abra uma vaga e toque em "Acompanhar esta vaga". ${onde}`;
}

/* ---------- Conta, só na versão com servidor ---------- */

async function mostrarConta() {
  const conta = await dados.verConta().catch(() => null);
  pegar('abrir-conta').hidden = false;
  pegar('abrir-conta').textContent = conta ? 'Sair' : 'Entrar';
  pegar('abrir-conta').onclick = async () => {
    if (!conta) return pegar('janela-conta').showModal();
    await dados.sair();
    await Promise.all([mostrarConta(), atualizarAcompanhadas()]);
    avisar('Você saiu da conta.');
  };
}

pegar('fechar-conta').addEventListener('click', () => pegar('janela-conta').close());
pegar('formulario-conta').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  const credenciais = { email: pegar('email').value, senha: pegar('senha').value };
  try {
    await (evento.submitter.value === 'criar' ? dados.criarConta : dados.entrar)(credenciais);
  } catch (erro) {
    pegar('erro-conta').textContent = erro.message;
    return;
  }
  evento.target.reset();
  pegar('erro-conta').textContent = '';
  pegar('janela-conta').close();
  await Promise.all([mostrarConta(), atualizarAcompanhadas()]);
  avisar('Pronto, você entrou na sua conta.');
});

/* ---------- Início ---------- */

try { curriculo.value = localStorage.getItem(CHAVE_DO_CURRICULO) || EXEMPLO; } catch { curriculo.value = EXEMPLO; }
pegar('titulo-acompanhamento').tabIndex = -1;
pegar('ajuda-curriculo').textContent = dados.exigeConta
  ? 'O texto é usado só para comparar e não fica guardado no servidor.'
  : 'O texto fica no seu aparelho e não é enviado para nenhum lugar.';

await Promise.all([atualizarAcompanhadas(), dados.exigeConta && mostrarConta()]);
try {
  vagas = await buscarVagas();
  if (!vagas.length) pegar('situacao-vagas').textContent = 'Nenhuma vaga aberta agora. Você pode colar uma vaga.';
} catch {
  pegar('situacao-vagas').textContent = 'Não consegui buscar as vagas no GitHub agora. Você ainda pode colar uma vaga.';
}
await compararTudo();

// Roda o motor em Python fora da linha principal, para a página não travar.
import { loadPyodide } from 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs';

const ARQUIVOS = ['__init__.py', 'comparar.py', 'curriculo.py', 'habilidades.py', 'texto.py', 'vaga.py'];

const comparar = preparar();
comparar.catch(() => {}); // o erro aparece em quem pedir uma comparação

async function preparar() {
  const python = await loadPyodide();
  python.FS.mkdirTree('/projeto/radar');

  await Promise.all(ARQUIVOS.map(async (nome) => {
    const resposta = await fetch(new URL(`../radar/${nome}`, import.meta.url));
    if (!resposta.ok) throw new Error(`Não foi possível carregar ${nome}`);
    python.FS.writeFile(`/projeto/radar/${nome}`, await resposta.text());
  }));

  return python.runPython(`
import json, sys
from dataclasses import asdict
sys.path.insert(0, "/projeto")
from radar import comparar
lambda curriculo, vagas: json.dumps([asdict(comparar(vaga, curriculo)) for vaga in json.loads(vagas)])
`);
}

onmessage = async ({ data: { numero, curriculo, vagas } }) => {
  try {
    const resultado = (await comparar)(curriculo, JSON.stringify(vagas));
    postMessage({ numero, resultado: JSON.parse(resultado) });
  } catch (erro) {
    postMessage({ numero, erro: String(erro) });
  }
};

// O JavaScript da página tem que chegar no mesmo laudo e no mesmo resumo do Python.
//   npm test
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { conferir, selar, partes, montar } from '../js/conferir.js';
import { chamadas } from '../js/resumo.js';

const raiz = new URL('..', import.meta.url);
const linhas = readFileSync(new URL('exemplo/sessao.jsonl', raiz), 'utf8').split('\n').filter(Boolean);

test('a sessão de exemplo está inteira', async () => {
  const c = await conferir(linhas);
  assert.equal(c.inteiro, true); assert.equal(c.fechado, true); assert.equal(c.total, 29); assert.deepEqual(c.problemas, []);
});

test('o resumo em JavaScript é igual ao do Python', async () => {
  const c = await conferir(linhas);
  const esperado = JSON.parse(readFileSync(new URL('exemplo/resumo.json', raiz), 'utf8'));
  assert.deepEqual(chamadas(c.registros.map((r) => r.corpo)), esperado);
});

test('mexer no texto aparece no próprio registro', async () => {
  const copia = [...linhas], alvo = copia.findIndex((l) => l.includes('"preco":17.9'));
  assert.ok(alvo > 0);
  copia[alvo] = copia[alvo].replace('"preco":17.9', '"preco":1.79');
  const c = await conferir(copia);
  assert.equal(c.inteiro, false); assert.deepEqual(c.problemas, [alvo]); assert.equal(c.registros[alvo].estado, 'alterado');
});

test('mexer e refazer o selo quebra o elo do registro seguinte', async () => {
  const copia = [...linhas], alvo = copia.findIndex((l) => l.includes('"preco":17.9'));
  const texto = partes(copia[alvo]).texto.replace('"preco":17.9', '"preco":1.79');
  copia[alvo] = montar(await selar(texto), texto);
  const c = await conferir(copia);
  assert.equal(c.registros[alvo].estado, 'ok'); assert.equal(c.registros[alvo + 1].estado, 'elo'); assert.equal(c.primeiro_problema, alvo + 1);
});

test('apagar um registro e cortar o fim', async () => {
  const sem = [...linhas.slice(0, 5), ...linhas.slice(6)];
  assert.equal((await conferir(sem)).primeiro_problema, 5);
  const cortada = await conferir(linhas.slice(0, -3), (await conferir(linhas)).selo_final);
  assert.equal(cortada.fechado, false); assert.equal(cortada.selo_final_bate, false); assert.equal(cortada.inteiro, false);
});

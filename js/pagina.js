// A página: abre a gravação, confere a corrente e deixa rever a sessão.
import { conferir, selar, partes, montar } from './conferir.js';
import { chamadas } from './resumo.js';

const $ = (s) => document.querySelector(s);
const el = (tag, attrs = {}, ...filhos) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v); }
  e.append(...filhos);
  return e;
};
const seg = (ms) => (ms / 1000).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' s';
const tempo = (ms) => (ms < 1000 ? `${ms} ms` : seg(ms));
const ROTULO = { ok: 'confere', alterado: 'o texto não bate com o selo', elo: 'não está preso no registro de cima', ilegivel: 'não tem o formato do diário' };
const PRECO = /"preco":\s*17\.9/;

let original = [], linhas = [], laudo = null, lista = [], ferramentas = [], total = 1, escolhida = null, mexida = null, tocando = false, exemplo = true;

async function carregar(texto, manter = false) {
  linhas = texto.split('\n').map((l) => l.replace(/\r$/, '')).filter((l) => l.trim());
  if (!manter) { original = [...linhas]; mexida = null; }
  laudo = await conferir(linhas);
  const corpos = laudo.registros.map((r) => r.corpo).filter(Boolean);
  lista = chamadas(corpos);
  ferramentas = lista.filter((c) => c.tipo === 'ferramenta');
  total = Math.max(1, ...corpos.map((c) => c.ms || 0));
  parar();
  desenhar();
}

const perguntasDe = (c) => lista.filter((p) => p.tipo === 'pergunta' && p.durante === c.n);

function estado(c) {
  const ps = perguntasDe(c);
  if (ps.some((p) => p.resposta && p.resposta !== 'accept')) return ['uma pessoa disse não', true];
  if (c.erro) return ['voltou com erro', true];
  if (ps.some((p) => p.resposta === 'accept')) return ['uma pessoa autorizou', false];
  if (c.n_resposta === null) return ['ficou sem resposta', true];
  return ['feito', false];
}

function veredito() {
  const d = $('#laudo'), p = (classe, texto) => el('p', { class: classe, text: texto });
  const bom = laudo.total > 0 && laudo.inteiro && laudo.fechado;
  d.classList.toggle('ruim', !bom);
  d.replaceChildren();
  if (!laudo.total) return d.append(p('veredito', 'Esse arquivo não parece uma gravação da caixa-preta.'));
  if (bom) {
    d.append(p('veredito', `Gravação inteira. Os ${laudo.total} registros conferem, do primeiro ao último.`));
    if (!laudo.selos_conferidos) d.append(p('mais', 'Ela foi gravada com chave. Aqui só os elos são conferidos. Os selos conferem com o comando verificar e a chave.'));
  } else if (!laudo.inteiro) {
    const n = laudo.primeiro_problema, e = laudo.registros[n].estado;
    if (e === 'alterado') d.append(p('veredito', `Não confere. O registro ${n} foi mexido depois de gravado.`), p('mais', 'O texto dele não bate mais com o selo.'));
    else if (e === 'elo') d.append(p('veredito', `Não confere. O registro ${n} não está mais preso no de cima.`), p('mais', `Alguém trocou, apagou ou refez o registro ${n - 1}. Dali para baixo, nada tem garantia.`));
    else d.append(p('veredito', `Não confere. O registro ${n} não tem o formato do diário.`));
  } else d.append(p('veredito', 'Gravação sem fecho. Ela foi interrompida ou cortada no fim.'));
  if (mexida) {
    d.append(p('mais', mexida.refazer
      ? `O que eu fiz: ${mexida.oque} no registro ${mexida.n} e refiz o selo dele. O registro ${mexida.n + 1} ainda guarda o selo antigo.`
      : `O que eu fiz: ${mexida.oque} no registro ${mexida.n}, sem tocar no selo.`));
  }
  d.append(p('selo', `selo final ${laudo.selo_final}`));
}

function leitura(c) {
  const a = $('#leitura');
  a.replaceChildren();
  if (!c) return a.append(el('p', { class: 'quando', text: 'Essa gravação não tem chamada de ferramenta.' }));
  a.append(el('h2', { text: c.nome || c.metodo }),
    el('p', { class: 'quando', text: `Pedido aos ${seg(c.ms)}` + (c.duracao === null ? ', sem resposta.' : `, resposta em ${tempo(c.duracao)}.`) }));
  const args = Object.entries(c.argumentos || {});
  if (args.length) a.append(el('dl', { class: 'args' }, ...args.map(([k, v]) => el('div', {}, el('dt', { text: k }), el('dd', { text: typeof v === 'string' ? v : JSON.stringify(v) })))));
  for (const pg of perguntasDe(c)) {
    const frase = pg.resposta === 'accept' ? `Respondeu sim, depois de ${tempo(pg.duracao)}.` : pg.resposta === 'decline' ? `Respondeu não, depois de ${tempo(pg.duracao)}.` : pg.resposta ? 'Fechou a pergunta sem responder.' : 'Não respondeu.';
    a.append(el('h3', { text: 'O servidor parou e perguntou a uma pessoa' }), el('blockquote', { text: pg.mensagem || '' }),
      el('p', { class: 'resposta ' + (pg.resposta === 'accept' ? 'sim' : 'nao'), text: frase }));
  }
  if (c.n_resposta !== null) {
    let volta = typeof c.resultado === 'string' ? c.resultado : JSON.stringify(c.resultado, null, 1);
    if (volta && volta.length > 900) volta = volta.slice(0, 900) + '\n… (cortado aqui; a gravação tem o resto)';
    a.append(el('h3', { text: c.erro ? 'O que voltou: um erro' : 'O que voltou' }), el('pre', { tabindex: '0', text: volta ?? '' }));
  }
  a.append(el('p', { class: 'registros', text: c.n_resposta === null ? `Registro ${c.n} da corrente.` : `Registros ${c.n} a ${c.n_resposta} da corrente.` }));
}

function escolher(c) {
  escolhida = c;
  document.querySelectorAll('[data-chamada]').forEach((e) => e.setAttribute('aria-current', String(c && +e.dataset.chamada === c.n)));
  leitura(c);
}

function cru(r) {
  const p = $('#cru');
  p.hidden = false;
  document.querySelectorAll('#elos button').forEach((b) => b.setAttribute('aria-current', String(+b.textContent === r.n)));
  let corpo = r.corpo ? JSON.stringify(r.corpo.msg, null, 1) : linhas[r.n];
  if (corpo.length > 2600) corpo = corpo.slice(0, 2600) + '\n… (cortado aqui; a gravação tem o resto)';
  p.textContent = `registro ${r.n}: ${ROTULO[r.estado]}\nselo      ${r.selo ?? '?'}\nanterior  ${r.corpo ? r.corpo.anterior : '?'}\nde        ${r.corpo ? r.corpo.de : '?'}\n\n${corpo}`;
}

function desenhar() {
  veredito();
  const pct = (ms) => (100 * ms / total).toFixed(3);
  $('#pedidos').replaceChildren(...ferramentas.map((c) => {
    const [texto] = estado(c);
    const b = el('button', { type: 'button', class: 'barra' + (c.erro ? ' erro' : ''), 'data-chamada': c.n, 'data-ms': c.ms, 'aria-label': `${c.nome}, aos ${seg(c.ms)}, ${texto}`, title: c.nome });
    b.style.left = `min(${pct(c.ms)}%, calc(100% - 12px))`;
    b.style.width = `${pct(c.duracao || 0)}%`;
    b.onclick = () => escolher(c);
    return b;
  }));
  $('#pessoas').replaceChildren(...lista.filter((p) => p.tipo === 'pergunta' && p.resposta).map((p) => {
    const sim = p.resposta === 'accept', s = el('span', { class: 'voto ' + (sim ? 'sim' : 'nao'), 'data-ms': p.ms + p.duracao, text: sim ? 'sim' : 'não' });
    s.style.left = `clamp(22px, ${pct(p.ms + p.duracao)}%, calc(100% - 22px))`;
    return s;
  }));
  const passo = total <= 20000 ? 2000 : total <= 120000 ? 10000 : total <= 900000 ? 60000 : 600000, marcas = [];
  for (let t = 0; t <= total; t += passo) { const s = el('span', { text: passo < 60000 ? `${t / 1000} s` : `${t / 60000} min` }); s.style.left = `clamp(10px, ${pct(t)}%, calc(100% - 14px))`; marcas.push(s); }
  $('#regua').replaceChildren(...marcas);
  $('#lista').replaceChildren(...ferramentas.map((c) => {
    const [texto, ruim] = estado(c);
    const b = el('button', { type: 'button', 'data-chamada': c.n, 'data-ms': c.ms },
      el('span', { class: 'hora', text: seg(c.ms) }), el('span', { class: 'nome', text: c.nome || c.metodo }), el('span', { class: 'estado' + (ruim ? ' ruim' : ''), text: texto }));
    b.onclick = () => escolher(c);
    return el('li', {}, b);
  }));
  const primeiro = laudo.primeiro_problema;
  $('#elos').replaceChildren(...laudo.registros.map((r) => {
    const b = el('button', { type: 'button', text: String(r.n), 'aria-label': `Registro ${r.n}: ${ROTULO[r.estado]}` });
    b.onclick = () => cru(r);
    const li = el('li', {}, b);
    if (r.estado !== 'ok') li.classList.add('quebra'); else if (primeiro !== null && r.n > primeiro) li.classList.add('depois');
    if (laudo.registros[r.n + 1] && laudo.registros[r.n + 1].estado === 'elo') li.classList.add('solto');
    return li;
  }));
  $('#cru').hidden = true;
  const achado = escolhida && ferramentas.find((c) => c.n === escolhida.n);
  escolher(achado || ferramentas.find((c) => perguntasDe(c).length) || ferramentas[0] || null);
  $('#mexer').textContent = exemplo ? 'Mexer no preço gravado' : 'Mexer num registro';
  $('#desfazer').hidden = !mexida;
}

// ---------------------------------------------------------------- rever a sessão

function parar() {
  tocando = false;
  $('#fita').classList.remove('tocando');
  document.querySelectorAll('.futuro').forEach((e) => e.classList.remove('futuro'));
  $('#tocar').textContent = 'Rever a sessão';
}

function tocar() {
  if (tocando) return parar();
  const fita = $('#fita'), itens = [...document.querySelectorAll('[data-ms]')], dura = Math.min(9000, Math.max(4000, total / 2)), t0 = performance.now();
  tocando = true;
  fita.classList.add('tocando');
  $('#tocar').textContent = 'Parar';
  const quadro = (agora) => {
    if (!tocando) return;
    const p = Math.min(1, (agora - t0) / dura), ms = p * total;
    fita.style.setProperty('--p', p.toFixed(4));
    itens.forEach((e) => e.classList.toggle('futuro', +e.dataset.ms > ms));
    const atual = [...ferramentas].reverse().find((c) => c.ms <= ms);
    if (atual && atual !== escolhida) escolher(atual);
    if (p < 1) requestAnimationFrame(quadro); else parar();
  };
  requestAnimationFrame(quadro);
}

// ---------------------------------------------------------------- mexer na gravação, pra ver o alarme tocar

async function mexer(refazer) {
  let n = original.findIndex((l) => l.includes('tools/call') && PRECO.test(l)), novo, oque;
  if (n >= 0) { novo = partes(original[n]).texto.replace(PRECO, '"preco":1.79'); oque = 'troquei o preço de 17,90 para 1,79'; }
  else {
    n = original.findIndex((l) => l.includes('"method":"tools/call"'));
    if (n < 0) n = Math.min(1, original.length - 1);
    if (n < 0) return;
    const texto = partes(original[n]).texto, i = texto.lastIndexOf('"');
    novo = texto.slice(0, i) + ' ' + texto.slice(i);
    oque = 'acrescentei um espaço num texto';
  }
  const copia = [...original];
  copia[n] = montar(refazer ? await selar(novo) : partes(original[n]).selo, novo);
  mexida = { n, refazer, oque };
  await carregar(copia.join('\n'), true);
  const c = ferramentas.find((x) => x.n === n);
  if (c) escolher(c);
  $('#laudo').scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
}

$('#tocar').onclick = tocar;
$('#mexer').onclick = () => mexer(false);
$('#refazer').onclick = () => mexer(true);
$('#desfazer').onclick = () => carregar(original.join('\n'));
$('#arquivo').onchange = async (e) => {
  const arq = e.target.files[0];
  if (!arq) return;
  exemplo = false; escolhida = null;
  await carregar(await arq.text());
};

fetch('exemplo/sessao.jsonl').then((r) => (r.ok ? r.text() : '')).then((t) => carregar(t)).catch(() => carregar(''));

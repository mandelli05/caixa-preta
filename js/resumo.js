// Junta cada pedido com a sua resposta. É a mesma conta do resumo.py; um teste compara os dois.

function textoDoResultado(r) {
  if (!r || typeof r !== 'object' || Array.isArray(r)) return r;
  if ('structuredContent' in r) return r.structuredContent;
  const ps = (r.content || []).filter((c) => c && typeof c === 'object' && c.type === 'text').map((c) => c.text).filter(Boolean);
  return ps.length ? ps.join('\n') : r;
}

export function chamadas(corpos) {
  const saida = [], abertas = new Map();
  for (const c of corpos) {
    const msg = c.msg, de = c.de;
    if ((de !== 'cliente' && de !== 'servidor') || !msg || typeof msg !== 'object' || Array.isArray(msg)) continue;
    if ('method' in msg) {
      const metodo = msg.method, params = msg.params || {};
      const tipo = metodo === 'tools/call' ? 'ferramenta' : metodo === 'elicitation/create' ? 'pergunta' : 'id' in msg ? 'protocolo' : 'aviso';
      const ch = { tipo, metodo, de, n: c.n, ms: c.ms, n_resposta: null, duracao: null, erro: false, resultado: null };
      if (tipo === 'ferramenta') Object.assign(ch, { nome: params.name ?? null, argumentos: params.arguments || {}, perguntas: [] });
      else if (tipo === 'pergunta') {
        Object.assign(ch, { mensagem: params.message ?? null, resposta: null, conteudo: null });
        const pendentes = [...abertas.values()].filter((x) => x.tipo === 'ferramenta');
        if (pendentes.length === 1) { pendentes[0].perguntas.push(c.n); ch.durante = pendentes[0].n; }
      }
      saida.push(ch);
      if ('id' in msg) abertas.set(de + ':' + JSON.stringify(msg.id), ch);
    } else if ('id' in msg) {
      const chave = (de === 'cliente' ? 'servidor' : 'cliente') + ':' + JSON.stringify(msg.id), ch = abertas.get(chave);
      if (!ch) continue;
      abertas.delete(chave);
      ch.n_resposta = c.n; ch.duracao = c.ms - ch.ms;
      if ('error' in msg) { ch.erro = true; ch.resultado = msg.error && typeof msg.error === 'object' ? msg.error.message ?? null : msg.error; }
      else {
        const r = msg.result;
        if (ch.tipo === 'pergunta' && r && typeof r === 'object') { ch.resposta = r.action ?? null; ch.conteudo = r.content ?? null; }
        else { ch.erro = Boolean(r && typeof r === 'object' && r.isError); ch.resultado = textoDoResultado(r); }
      }
    }
  }
  return saida;
}

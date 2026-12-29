// Confere a gravação no navegador (ou no Node), do mesmo jeito que o programa em Python.
// O selo é o SHA-256 do texto do corpo, letra por letra, como está na linha: ninguém precisa reescrever o JSON.

export const ZERO = '0'.repeat(64);
const INICIO = '{"selo":"', MEIO = '","corpo":';

export async function selar(texto) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(texto));
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

export const partes = (linha) => ({ selo: linha.slice(9, 73), texto: linha.slice(83, -1) });
export const montar = (selo, texto) => INICIO + selo + MEIO + texto + '}';

/** linhas: uma por registro, sem a quebra de linha no fim. Devolve o mesmo laudo do conferir() em Python. */
export async function conferir(linhas, seloFinal = null) {
  const registros = [];
  let anterior = ZERO, comChave = false;
  linhas = linhas.filter((l) => l.trim());
  for (let i = 0; i < linhas.length; i++) {
    const linha = linhas[i], r = { n: i, estado: 'ok', selo: null, corpo: null };
    if (!(linha.startsWith(INICIO) && linha.slice(73, 83) === MEIO && linha.endsWith('}'))) {
      r.estado = 'ilegivel'; registros.push(r); anterior = null; continue;
    }
    const { selo, texto } = partes(linha);
    r.selo = selo;
    try { r.corpo = JSON.parse(texto); } catch { r.estado = 'ilegivel'; registros.push(r); anterior = selo; continue; }
    const corpo = r.corpo;
    if (i === 0) comChave = Boolean(corpo.msg && corpo.msg.abre && corpo.msg.abre.com_chave);
    if (!comChave && (await selar(texto)) !== selo) r.estado = 'alterado';
    if (r.estado === 'ok' && (corpo.anterior !== anterior || corpo.n !== i)) r.estado = 'elo';
    registros.push(r); anterior = selo;
  }
  const problemas = registros.filter((r) => r.estado !== 'ok').map((r) => r.n);
  const ultimo = registros[registros.length - 1] || null;
  const fechado = Boolean(ultimo && ultimo.corpo && ultimo.corpo.msg && typeof ultimo.corpo.msg === 'object' && 'fecha' in ultimo.corpo.msg);
  const seloBate = seloFinal === null ? null : Boolean(ultimo && ultimo.selo === seloFinal);
  return {
    registros, total: registros.length, problemas, primeiro_problema: problemas.length ? problemas[0] : null,
    fechado, selo_final: ultimo ? ultimo.selo : null, selo_final_bate: seloBate, selos_conferidos: !comChave,
    inteiro: registros.length > 0 && problemas.length === 0 && seloBate !== false,
  };
}

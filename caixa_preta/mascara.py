"""O que não deve ficar gravado: senha, token, CPF, cartão, e-mail e telefone.

A mensagem segue inteira para o servidor. Só a cópia que vai para o diário é que passa por aqui.
"""
from __future__ import annotations

import re
from typing import Any

OCULTO = "«oculto»"
CHAVES = re.compile(r"senha|password|passwd|token|secret|segredo|api[-_]?key|authorization|cookie|cvv", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
CARTAO = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
TELEFONE = re.compile(r"(?<![\d.])(?:\+?55[ ]?)?\(?\d{2}\)?[ ]?9?\d{4}[- ]?\d{4}(?![\d.])")
PORTADOR = re.compile(r"\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{8,}")
NO_TEXTO = re.compile(r'("?(?:senha|password|token|secret|segredo|api[-_]?key)"?\s*[:=]\s*)("[^"]*"|[^\s,;}"]+)', re.I)


def cpf_vale(texto: str) -> bool:
    d = [int(c) for c in texto if c.isdigit()]
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        if (sum(d[i] * (n + 1 - i) for i in range(n)) * 10) % 11 % 10 != d[n]:
            return False
    return True


def cartao_vale(texto: str) -> bool:
    d = [int(c) for c in texto if c.isdigit()]
    if not 13 <= len(d) <= 19:
        return False
    soma = sum(x if i % 2 == 0 else (x * 2 - 9 if x * 2 > 9 else x * 2) for i, x in enumerate(reversed(d)))
    return soma % 10 == 0


def _texto(t: str) -> str:
    t = PORTADOR.sub(lambda m: m.group(1) + " " + OCULTO, t)
    t = NO_TEXTO.sub(lambda m: m.group(1) + '"' + OCULTO + '"', t)
    t = EMAIL.sub("«e-mail»", t)
    t = CARTAO.sub(lambda m: "«cartão»" if cartao_vale(m.group()) else m.group(), t)
    t = CPF.sub(lambda m: "«cpf»" if cpf_vale(m.group()) else m.group(), t)
    t = TELEFONE.sub(lambda m: "«telefone»" if sum(c.isdigit() for c in m.group()) >= 10 else m.group(), t)
    return t


def ocultar(valor: Any) -> Any:
    """Devolve uma cópia sem os dados que não devem ficar gravados."""
    if isinstance(valor, dict):
        return {k: (OCULTO if CHAVES.search(str(k)) and not isinstance(v, (dict, list)) else ocultar(v)) for k, v in valor.items()}
    if isinstance(valor, list):
        return [ocultar(v) for v in valor]
    if isinstance(valor, str):
        return _texto(valor)
    return valor

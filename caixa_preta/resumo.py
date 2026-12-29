"""Junta cada pedido com a sua resposta e conta a história da sessão em chamadas."""
from __future__ import annotations

from typing import Any


def _texto_do_resultado(resultado: Any) -> Any:
    if not isinstance(resultado, dict):
        return resultado
    if "structuredContent" in resultado:
        return resultado["structuredContent"]
    partes = [c.get("text") for c in resultado.get("content", []) if isinstance(c, dict) and c.get("type") == "text"]
    return "\n".join(p for p in partes if p) if partes else resultado


def chamadas(corpos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """corpos: o campo "corpo" de cada registro, na ordem. Devolve as chamadas, na ordem em que começaram.

    tipo "ferramenta": a IA pediu para usar uma ferramenta (tools/call)
    tipo "pergunta":   o servidor parou para perguntar a uma pessoa (elicitation/create)
    tipo "protocolo":  o resto da conversa (initialize, tools/list...)
    tipo "aviso":      mensagem sem resposta (notifications/...)
    """
    saida: list[dict[str, Any]] = []
    abertas: dict[tuple[str, Any], dict[str, Any]] = {}
    for c in corpos:
        msg, de = c.get("msg"), c.get("de")
        if de not in ("cliente", "servidor") or not isinstance(msg, dict):
            continue
        if "method" in msg:
            metodo, params = msg["method"], msg.get("params") or {}
            tipo = "ferramenta" if metodo == "tools/call" else "pergunta" if metodo == "elicitation/create" else "protocolo" if "id" in msg else "aviso"
            ch = {"tipo": tipo, "metodo": metodo, "de": de, "n": c["n"], "ms": c["ms"], "n_resposta": None, "duracao": None, "erro": False, "resultado": None}
            if tipo == "ferramenta":
                ch.update(nome=params.get("name"), argumentos=params.get("arguments") or {}, perguntas=[])
            elif tipo == "pergunta":
                ch.update(mensagem=params.get("message"), resposta=None, conteudo=None)
                pendentes = [x for x in abertas.values() if x["tipo"] == "ferramenta"]
                if len(pendentes) == 1:
                    pendentes[0]["perguntas"].append(c["n"])
                    ch["durante"] = pendentes[0]["n"]
            saida.append(ch)
            if "id" in msg:
                abertas[(de, msg["id"])] = ch
        elif "id" in msg:
            ch = abertas.pop(("servidor" if de == "cliente" else "cliente", msg["id"]), None)
            if ch is None:
                continue
            ch["n_resposta"], ch["duracao"] = c["n"], c["ms"] - ch["ms"]
            if "error" in msg:
                ch["erro"], ch["resultado"] = True, msg["error"].get("message") if isinstance(msg["error"], dict) else msg["error"]
            else:
                r = msg.get("result")
                if ch["tipo"] == "pergunta" and isinstance(r, dict):
                    ch["resposta"], ch["conteudo"] = r.get("action"), r.get("content")
                else:
                    ch["erro"] = bool(isinstance(r, dict) and r.get("isError"))
                    ch["resultado"] = _texto_do_resultado(r)
    return saida

"""O diário: uma linha por mensagem, cada uma presa na anterior por um selo.

Cada linha é um JSON assim:

    {"selo":"<64 letras>","corpo":{"n":3,"ms":412,"quando":"...","de":"cliente","msg":{...},"anterior":"<selo da linha de cima>"}}

O selo é o SHA-256 do texto do corpo, letra por letra, do jeito que está na linha. Quem confere não
precisa escrever o JSON de novo, então Python e JavaScript chegam sempre no mesmo selo.
Com uma chave, o selo passa a ser um HMAC: sem a chave, ninguém consegue refazer.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from datetime import datetime, timezone
from typing import Any, Iterable

ZERO = "0" * 64
INICIO, MEIO = '{"selo":"', '","corpo":'


def selar(texto: str, chave: bytes | None = None) -> str:
    dados = texto.encode("utf-8")
    return hmac.new(chave, dados, hashlib.sha256).hexdigest() if chave else hashlib.sha256(dados).hexdigest()


class Diario:
    """Escreve os registros. Nunca escreve por cima de uma gravação que já existe."""

    def __init__(self, caminho: str, chave: bytes | None = None, **abre: Any) -> None:
        self._arq = open(caminho, "x", encoding="utf-8", newline="\n")
        self._chave, self._anterior, self._n = chave, ZERO, 0
        self._t0, self._trava = time.monotonic(), threading.Lock()
        self.anotar("caixa", {"abre": {"formato": 1, "com_chave": bool(chave), **abre}})

    def anotar(self, de: str, msg: Any) -> str:
        with self._trava:
            corpo = json.dumps(
                {"n": self._n, "ms": round((time.monotonic() - self._t0) * 1000),
                 "quando": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                 "de": de, "msg": msg, "anterior": self._anterior},
                ensure_ascii=False, separators=(",", ":"))
            selo = selar(corpo, self._chave)
            self._arq.write(INICIO + selo + MEIO + corpo + "}\n")
            self._arq.flush()
            self._anterior, self._n = selo, self._n + 1
            return selo

    def fechar(self, **fecha: Any) -> str:
        """Escreve o último registro e devolve o selo final. Guarde esse selo em outro lugar."""
        selo = self.anotar("caixa", {"fecha": fecha})
        self._arq.close()
        return selo


def conferir(linhas: Iterable[str], chave: bytes | None = None, selo_final: str | None = None) -> dict[str, Any]:
    """Confere a gravação inteira. Cada registro sai com um estado:

    ok        o selo bate com o texto e o elo bate com o registro de cima
    alterado  o texto do registro não bate com o selo dele: alguém mexeu depois de gravado
    elo       o registro não aponta para o de cima: sumiu, entrou ou trocou de lugar um registro
    ilegivel  a linha não tem o formato do diário
    """
    registros: list[dict[str, Any]] = []
    anterior, com_chave = ZERO, False
    for i, linha in enumerate(x.rstrip("\n") for x in linhas if x.strip()):
        r: dict[str, Any] = {"n": i, "estado": "ok", "selo": None, "corpo": None}
        if not (linha.startswith(INICIO) and linha[73:83] == MEIO and linha.endswith("}")):
            r["estado"] = "ilegivel"
            registros.append(r)
            anterior = None
            continue
        selo, texto = linha[9:73], linha[83:-1]
        r["selo"] = selo
        try:
            r["corpo"] = corpo = json.loads(texto)
        except ValueError:
            r["estado"] = "ilegivel"
            registros.append(r)
            anterior = selo
            continue
        if i == 0:
            com_chave = bool(isinstance(corpo.get("msg"), dict) and corpo["msg"].get("abre", {}).get("com_chave"))
        if com_chave and not chave:
            pass   # sem a chave não dá pra refazer o selo; os elos ainda são conferidos
        elif selar(texto, chave) != selo:
            r["estado"] = "alterado"
        if r["estado"] == "ok" and (corpo.get("anterior") != anterior or corpo.get("n") != i):
            r["estado"] = "elo"
        registros.append(r)
        anterior = selo
    problemas = [r["n"] for r in registros if r["estado"] != "ok"]
    ultimo = registros[-1] if registros else None
    fechado = bool(ultimo and ultimo["corpo"] and isinstance(ultimo["corpo"].get("msg"), dict) and "fecha" in ultimo["corpo"]["msg"])
    selo_bate = None if selo_final is None else bool(ultimo and ultimo["selo"] == selo_final)
    return {
        "registros": registros, "total": len(registros), "problemas": problemas,
        "primeiro_problema": problemas[0] if problemas else None,
        "fechado": fechado, "selo_final": ultimo["selo"] if ultimo else None, "selo_final_bate": selo_bate,
        "selos_conferidos": not (com_chave and not chave),
        "inteiro": bool(registros) and not problemas and selo_bate is not False,
    }


def ler(caminho: str) -> list[str]:
    with open(caminho, encoding="utf-8") as arq:
        return arq.readlines()

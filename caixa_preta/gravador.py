"""O gravador: fica no meio do caminho entre o cliente e o servidor MCP e anota tudo o que passa.

    cliente (a IA)  <->  caixa-preta  <->  servidor MCP de verdade

O MCP pela entrada e saída padrão manda uma mensagem JSON por linha. O gravador lê a linha,
grava e só então entrega. Se não der pra gravar, ele para: nada passa sem registro.
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from typing import Any, BinaryIO, Sequence

from .mascara import ocultar
from .registro import Diario


def gravar(comando: Sequence[str], caminho: str, chave: bytes | None = None, mascarar: bool = True,
           entrada: BinaryIO | None = None, saida: BinaryIO | None = None) -> dict[str, Any]:
    entrada, saida = entrada or sys.stdin.buffer, saida or sys.stdout.buffer
    diario = Diario(caminho, chave, comando=list(comando), mascara=mascarar)
    proc = subprocess.Popen(list(comando), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    conta = {"cliente": 0, "servidor": 0}
    falhas: list[BaseException] = []

    def bomba(origem: BinaryIO, destino: BinaryIO, de: str) -> None:
        try:
            for linha in iter(origem.readline, b""):
                if linha.strip():
                    try:
                        msg = json.loads(linha)
                    except ValueError:
                        msg = {"bruto": linha.decode("utf-8", "replace").rstrip("\r\n")}
                    diario.anotar(de, ocultar(msg) if mascarar else msg)   # primeiro grava
                    conta[de] += 1
                destino.write(linha)                                         # depois entrega
                destino.flush()
        except (BrokenPipeError, ValueError):
            pass                       # o outro lado fechou a porta
        except BaseException as e:     # não conseguiu gravar: para tudo
            falhas.append(e)
            proc.kill()
        finally:
            if de == "cliente":
                try:
                    proc.stdin.close()
                except OSError:
                    pass

    ida = threading.Thread(target=bomba, args=(entrada, proc.stdin, "cliente"), daemon=True)
    volta = threading.Thread(target=bomba, args=(proc.stdout, saida, "servidor"), daemon=True)
    ida.start()
    volta.start()
    volta.join()
    codigo = proc.wait()
    try:
        selo = diario.fechar(saida=codigo, do_cliente=conta["cliente"], do_servidor=conta["servidor"], falha=str(falhas[0]) if falhas else None)
    except BaseException as e:
        falhas.append(e)
        selo = None
    return {"saida": 70 if falhas else codigo, "selo_final": selo, "mensagens": conta, "falha": str(falhas[0]) if falhas else None}

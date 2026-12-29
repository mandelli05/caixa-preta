"""Os comandos: gravar, verificar e resumo."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .gravador import gravar
from .registro import conferir, ler
from .resumo import chamadas

NOMES = {"alterado": "o texto não bate com o selo: alguém mexeu depois de gravado",
         "elo": "não aponta para o registro de cima: sumiu, entrou ou trocou de lugar um registro",
         "ilegivel": "a linha não tem o formato do diário"}


def _chave(nome: str | None) -> bytes | None:
    if not nome:
        return None
    valor = os.environ.get(nome)
    if not valor:
        sys.exit(f"A variável {nome} está vazia. Coloque a chave nela e rode de novo.")
    return valor.encode("utf-8")


def _destino(em: str) -> str:
    """Se --em for uma pasta, cada sessão ganha um arquivo novo, com data e hora no nome."""
    pasta = Path(em)
    if em.endswith(("/", os.sep)) or pasta.is_dir():
        pasta.mkdir(parents=True, exist_ok=True)
        return str(pasta / f"sessao-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.jsonl")
    return em


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(prog="caixa-preta", description="A caixa-preta dos agentes de IA.")
    sub = a.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gravar", help="fica entre o cliente e o servidor MCP e grava tudo")
    g.add_argument("--em", required=True, help="arquivo da gravação (não pode existir) ou uma pasta, que ganha um arquivo por sessão")
    g.add_argument("--chave-env", help="nome da variável de ambiente que guarda a chave do selo")
    g.add_argument("--sem-mascara", action="store_true", help="grava senha, CPF e e-mail como vieram")
    g.add_argument("comando", nargs=argparse.REMAINDER, help="-- comando do servidor MCP")
    v = sub.add_parser("verificar", help="confere se a gravação está inteira")
    v.add_argument("arquivo")
    v.add_argument("--selo", help="o selo final que você guardou em outro lugar")
    v.add_argument("--chave-env")
    r = sub.add_parser("resumo", help="mostra as chamadas da sessão")
    r.add_argument("arquivo")
    r.add_argument("--json", action="store_true")
    o = a.parse_args(argv)

    if o.cmd == "gravar":
        comando = o.comando[1:] if o.comando[:1] == ["--"] else o.comando
        if not comando:
            sys.exit("Faltou o comando do servidor: caixa-preta gravar --em sessao.jsonl -- comando do servidor")
        o.em = _destino(o.em)
        try:
            fim = gravar(comando, o.em, _chave(o.chave_env), mascarar=not o.sem_mascara)
        except FileExistsError:
            sys.exit(f"{o.em} já existe. A caixa-preta não grava por cima: escolha outro nome.")
        print(f"caixa-preta: {sum(fim['mensagens'].values())} mensagens em {o.em}. Selo final: {fim['selo_final']}", file=sys.stderr)
        return fim["saida"]

    if o.cmd == "verificar":
        c = conferir(ler(o.arquivo), _chave(o.chave_env), o.selo)
        for reg in c["registros"]:
            if reg["estado"] != "ok":
                print(f"registro {reg['n']}: {NOMES[reg['estado']]}")
        if not c["selos_conferidos"]:
            print("A gravação foi feita com chave. Sem ela, só os elos foram conferidos (use --chave-env).")
        if not c["fechado"]:
            print("A gravação não tem o registro de fecho: foi interrompida ou cortada no fim.")
        if c["selo_final_bate"] is False:
            print("O selo final não é o que você guardou: a gravação foi trocada ou refeita.")
        print(f"{c['total']} registros, {len(c['problemas'])} com problema. Selo final: {c['selo_final']}")
        print("INTEIRA" if c["inteiro"] and c["fechado"] else "NÃO CONFERE")
        return 0 if c["inteiro"] and c["fechado"] else 1

    c = conferir(ler(o.arquivo))
    lista = chamadas([reg["corpo"] for reg in c["registros"] if reg["corpo"]])
    if o.json:
        print(json.dumps(lista, ensure_ascii=False, indent=1))
        return 0
    for ch in lista:
        if ch["tipo"] == "ferramenta":
            marca = "ERRO" if ch["erro"] else "ok"
            print(f"{ch['ms'] / 1000:8.2f}s  {ch['nome']}({', '.join(f'{k}={json.dumps(x, ensure_ascii=False)}' for k, x in ch['argumentos'].items())})  {marca}  {ch['duracao']} ms")
        elif ch["tipo"] == "pergunta":
            print(f"{ch['ms'] / 1000:8.2f}s    perguntou a uma pessoa: {ch['resposta'] or 'sem resposta'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

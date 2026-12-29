import json
import subprocess
import sys
from pathlib import Path

from caixa_preta import chamadas, conferir, ler

FALSO = str(Path(__file__).parent / "servidor_falso.py")
PEDIDOS = [
    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "entrar", "arguments": {"usuario": "ana", "senha": "abc123"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "avisar", "arguments": {"para": "maria@exemplo.com", "texto": "preço é R$ 17,90 — ação"}}},
]
ENTRADA = "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in PEDIDOS) + "\n"


def roda(comando, entrada=ENTRADA):
    return subprocess.run(comando, input=entrada.encode("utf-8"), capture_output=True, timeout=30)


def test_o_que_passa_pelo_gravador_chega_igual(tmp_path):
    direto = roda([sys.executable, FALSO])
    arq = tmp_path / "s.jsonl"
    gravado = roda([sys.executable, "-m", "caixa_preta", "gravar", "--em", str(arq), "--", sys.executable, FALSO])
    assert gravado.returncode == 0 and gravado.stdout == direto.stdout      # byte por byte
    assert b"abc123" in gravado.stdout and b"maria@exemplo.com" in gravado.stdout   # o servidor recebeu tudo
    texto = arq.read_text(encoding="utf-8")
    assert "abc123" not in texto and "maria@exemplo.com" not in texto         # mas a gravação não guarda
    c = conferir(ler(str(arq)))
    assert c["inteiro"] and c["fechado"] and c["total"] == 7                   # abre + 3 + 2 + fecha
    assert c["registros"][-1]["corpo"]["msg"]["fecha"] == {"saida": 0, "do_cliente": 3, "do_servidor": 2, "falha": None}
    assert c["selo_final"].encode() in gravado.stderr
    ch = [x for x in chamadas([r["corpo"] for r in c["registros"]]) if x["tipo"] == "ferramenta"]
    assert [x["nome"] for x in ch] == ["entrar", "avisar"] and all(x["duracao"] is not None and not x["erro"] for x in ch)


def test_sem_mascara_guarda_como_veio(tmp_path):
    arq = tmp_path / "s.jsonl"
    roda([sys.executable, "-m", "caixa_preta", "gravar", "--em", str(arq), "--sem-mascara", "--", sys.executable, FALSO])
    assert "abc123" in arq.read_text(encoding="utf-8")


def test_codigo_de_saida_do_servidor_e_linha_que_nao_e_json(tmp_path):
    arq = tmp_path / "s.jsonl"
    r = roda([sys.executable, "-m", "caixa_preta", "gravar", "--em", str(arq), "--", sys.executable, FALSO], '{"jsonrpc":"2.0","id":1,"method":"sai"}\n')
    assert r.returncode == 3
    c = conferir(ler(str(arq)))
    assert c["inteiro"] and c["registros"][-1]["corpo"]["msg"]["fecha"]["saida"] == 3


def test_nao_grava_por_cima_e_verificar_devolve_erro(tmp_path):
    arq = tmp_path / "s.jsonl"
    base = [sys.executable, "-m", "caixa_preta"]
    assert roda(base + ["gravar", "--em", str(arq), "--", sys.executable, FALSO]).returncode == 0
    de_novo = roda(base + ["gravar", "--em", str(arq), "--", sys.executable, FALSO])
    assert de_novo.returncode != 0 and "já existe".encode() in de_novo.stderr
    assert roda(base + ["verificar", str(arq)], "").returncode == 0
    linhas = arq.read_text(encoding="utf-8").splitlines(keepends=True)
    qual = next(i for i, linha in enumerate(linhas) if '"ana"' in linha)
    linhas[qual] = linhas[qual].replace('"ana"', '"bia"')
    arq.write_text("".join(linhas), encoding="utf-8")
    ruim = roda(base + ["verificar", str(arq)], "")
    assert ruim.returncode == 1 and f"registro {qual}:".encode() in ruim.stdout and "NÃO CONFERE".encode() in ruim.stdout


def test_pasta_ganha_um_arquivo_por_sessao(tmp_path):
    pasta = tmp_path / "gravacoes"
    base = [sys.executable, "-m", "caixa_preta", "gravar", "--em", str(pasta) + "/", "--", sys.executable, FALSO]
    assert roda(base).returncode == 0 and roda(base).returncode == 0
    arquivos = sorted(pasta.glob("sessao-*.jsonl"))
    assert len(arquivos) == 2 and all(conferir(ler(str(a)))["inteiro"] for a in arquivos)

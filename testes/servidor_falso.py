"""Um servidor de mentira para os testes: responde cada pedido repetindo o que recebeu."""
import json
import sys

for linha in sys.stdin:
    if not linha.strip():
        continue
    msg = json.loads(linha)
    if "id" in msg and "method" in msg:
        if msg["method"] == "sai":
            sys.exit(3)
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": {"eco": msg.get("params")}}, ensure_ascii=False) + "\n")
        sys.stdout.flush()

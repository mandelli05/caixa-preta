"""Um cliente MCP mínimo, pela entrada e saída padrão: manda um pedido, espera a resposta e,
se o servidor parar para perguntar a uma pessoa, responde com o que o roteiro mandar."""
import json
import subprocess


class Cliente:
    def __init__(self, comando):
        self.proc = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.id = 0

    def _manda(self, obj):
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def avisa(self, metodo, params=None):
        self._manda({"jsonrpc": "2.0", "method": metodo, **({"params": params} if params else {})})

    def pede(self, metodo, params=None, pessoa=None):
        """pessoa(pergunta) devolve a resposta de quem autoriza: {"action": "accept", "content": {...}} ou {"action": "decline"}."""
        self.id += 1
        meu = self.id
        self._manda({"jsonrpc": "2.0", "id": meu, "method": metodo, **({"params": params} if params is not None else {})})
        while True:
            linha = self.proc.stdout.readline()
            if not linha:
                raise RuntimeError("o servidor fechou antes de responder")
            msg = json.loads(linha)
            if msg.get("id") == meu and "method" not in msg:
                return msg
            if "method" in msg and "id" in msg:       # o servidor está perguntando
                resposta = pessoa(msg) if pessoa and msg["method"] == "elicitation/create" else None
                if resposta is None:
                    self._manda({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "não sei responder isso"}})
                else:
                    self._manda({"jsonrpc": "2.0", "id": msg["id"], "result": resposta})

    def ferramenta(self, qual, pessoa=None, **argumentos):
        return self.pede("tools/call", {"name": qual, "arguments": argumentos}, pessoa)

    def abre(self, nome="cliente-de-exemplo"):
        r = self.pede("initialize", {"protocolVersion": "2025-06-18", "capabilities": {"elicitation": {}}, "clientInfo": {"name": nome, "version": "1"}})
        self.avisa("notifications/initialized")
        return r

    def fecha(self):
        self.proc.stdin.close()
        return self.proc.wait(timeout=20)

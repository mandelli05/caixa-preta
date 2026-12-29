"""Grava a sessão de exemplo: um cliente MCP de teste conversa com o mcp-tray (a loja de mentira)
e a caixa-preta fica no meio, anotando tudo.

    pip install mcp-tray   (ou PYTHONPATH apontando para o repositório do mcp-tray)
    python exemplo/gravar_exemplo.py

O roteiro é fixo. Não tem IA decidindo nada aqui: é para a gravação ser sempre a mesma história.
"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cliente import Cliente  # noqa: E402

AQUI = Path(__file__).parent
SAIDA = AQUI / "sessao.jsonl"


def pessoa(resposta, espera):
    """Quem autoriza demora um pouco para ler antes de responder."""
    def responde(pergunta):
        time.sleep(espera)
        esquema = pergunta["params"].get("requestedSchema", {}).get("properties", {})
        if resposta == "sim":
            return {"action": "accept", "content": {campo: True for campo in esquema}}
        return {"action": "decline"}
    return responde


def main():
    if SAIDA.exists():
        SAIDA.unlink()
    raiz = str(AQUI.parent)
    os.environ["PYTHONPATH"] = raiz + os.pathsep + os.environ.get("PYTHONPATH", "")
    c = Cliente([sys.executable, "-m", "caixa_preta", "gravar", "--em", str(SAIDA), "--", "python3", "-m", "mcp_tray", "--demo"])
    c.abre("agente-de-exemplo")
    c.pede("tools/list")
    time.sleep(0.4)
    c.ferramenta("buscar_produtos", nome="barbante")
    time.sleep(0.9)
    c.ferramenta("mudar_preco", pessoa("sim", 2.6), produto_id=103, preco=17.9, motivo="promoção de fim de mês")
    time.sleep(0.7)
    c.ferramenta("mudar_preco", pessoa("sim", 1.0), produto_id=104, preco=9.9, motivo="igualar o preço do concorrente")
    time.sleep(0.8)
    c.ferramenta("pedidos_parados", dias=3)
    time.sleep(0.6)
    c.ferramenta("ver_pedido", pedido_id=2033)
    time.sleep(0.9)
    c.ferramenta("mudar_situacao", pessoa("não", 2.1), pedido_id=2033, situacao="ENVIADO",
                 motivo="a cliente pediu pelo e-mail maria.souza@exemplo.com e pelo telefone (27) 99999-0000")
    time.sleep(0.7)
    c.ferramenta("mudar_estoque", pessoa("sim", 1.8), produto_id=103, estoque=12, motivo="chegou a reposição")
    time.sleep(0.5)
    c.ferramenta("diario_de_mudancas", limite=5)
    time.sleep(0.3)
    print("saída do gravador:", c.fecha())


if __name__ == "__main__":
    main()

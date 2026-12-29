"""A sessão de exemplo que acompanha o projeto tem que estar inteira e contar a história certa."""
from pathlib import Path

from caixa_preta import chamadas, conferir, ler

SESSAO = str(Path(__file__).parent.parent / "exemplo" / "sessao.jsonl")


def test_exemplo_inteiro():
    c = conferir(ler(SESSAO))
    assert c["inteiro"] and c["fechado"] and c["total"] == 29


def test_a_historia_do_exemplo():
    c = conferir(ler(SESSAO))
    ch = chamadas([r["corpo"] for r in c["registros"]])
    ferramentas = [x for x in ch if x["tipo"] == "ferramenta"]
    perguntas = [x for x in ch if x["tipo"] == "pergunta"]
    assert [x["nome"] for x in ferramentas] == ["buscar_produtos", "mudar_preco", "mudar_preco", "pedidos_parados", "ver_pedido", "mudar_situacao", "mudar_estoque", "diario_de_mudancas"]
    assert [x["resposta"] for x in perguntas] == ["accept", "decline", "accept"]
    barrada = ferramentas[2]
    assert barrada["erro"] and not barrada["perguntas"] and "limite da loja" in barrada["resultado"]
    assert all(len(x["perguntas"]) == 1 for x in (ferramentas[1], ferramentas[5], ferramentas[6]))
    texto = open(SESSAO, encoding="utf-8").read()
    assert "maria.souza" not in texto and "99999-0000" not in texto and "«e-mail»" in texto and "«telefone»" in texto

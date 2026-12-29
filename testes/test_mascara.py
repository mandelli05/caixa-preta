from caixa_preta.mascara import OCULTO, ocultar


def test_chaves_sensiveis():
    r = ocultar({"usuario": "ana", "senha": "abc123", "Authorization": "Bearer xyz", "config": {"api_key": "k-1", "limite": 5}})
    assert r == {"usuario": "ana", "senha": OCULTO, "Authorization": OCULTO, "config": {"api_key": OCULTO, "limite": 5}}


def test_cpf_so_quando_os_digitos_conferem():
    assert ocultar("CPF 529.982.247-25 da cliente") == "CPF «cpf» da cliente"
    assert ocultar("CPF 52998224725") == "CPF «cpf»"
    assert ocultar("pedido 123.456.789-00") == "pedido 123.456.789-00"


def test_email_telefone_e_cartao():
    assert ocultar("fale com maria.souza@exemplo.com") == "fale com «e-mail»"
    assert ocultar("ligar no (27) 99999-0000") == "ligar no «telefone»"
    assert ocultar("cartão 4111 1111 1111 1111") == "cartão «cartão»"
    assert ocultar("código 4111 1111 1111 1112") == "código 4111 1111 1111 1112"


def test_segredo_dentro_de_texto():
    assert ocultar('{"token": "abc.def", "nome": "x"}') == '{"token": "' + OCULTO + '", "nome": "x"}'
    assert ocultar("Authorization: Bearer eyJhbGciOi.abc") == "Authorization: Bearer " + OCULTO


def test_o_resto_fica_como_veio():
    msg = {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "mudar_preco", "arguments": {"produto_id": 103, "preco": 17.9, "motivo": "promoção de fim de mês", "ok": True, "x": None}}}
    assert ocultar(msg) == msg
    assert ocultar([1, 2.5, "R$ 1.234,56", "2026-12-29"]) == [1, 2.5, "R$ 1.234,56", "2026-12-29"]


def test_nao_muda_o_original():
    msg = {"senha": "abc"}
    ocultar(msg)
    assert msg == {"senha": "abc"}

import json

import pytest

from caixa_preta.registro import INICIO, MEIO, Diario, conferir, selar


def gravacao(tmp_path, chave=None, n=5):
    caminho = tmp_path / "s.jsonl"
    d = Diario(str(caminho), chave, comando=["x"])
    for i in range(n):
        d.anotar("cliente" if i % 2 == 0 else "servidor", {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"preco": 17.9 + i}})
    selo = d.fechar(saida=0)
    return caminho.read_text(encoding="utf-8").splitlines(keepends=True), selo


def trocar(linha, de, para, chave=None, refazer_selo=False):
    texto = linha.rstrip("\n")[83:-1].replace(de, para)
    selo = selar(texto, chave) if refazer_selo else linha[9:73]
    return INICIO + selo + MEIO + texto + "}\n"


def test_gravacao_inteira(tmp_path):
    linhas, selo = gravacao(tmp_path)
    c = conferir(linhas, selo_final=selo)
    assert c["inteiro"] and c["fechado"] and c["total"] == 7 and c["selo_final"] == selo
    assert [r["corpo"]["n"] for r in c["registros"]] == list(range(7))
    for linha in linhas:
        json.loads(linha)   # cada linha é um JSON comum


def test_mexer_no_texto_aparece_no_proprio_registro(tmp_path):
    linhas, _ = gravacao(tmp_path)
    linhas[3] = trocar(linhas[3], "19.9", "1.99")
    c = conferir(linhas)
    assert not c["inteiro"] and c["primeiro_problema"] == 3
    assert [r["estado"] for r in c["registros"]] == ["ok", "ok", "ok", "alterado", "ok", "ok", "ok"]


def test_refazer_o_selo_quebra_o_elo_seguinte(tmp_path):
    linhas, _ = gravacao(tmp_path)
    linhas[3] = trocar(linhas[3], "19.9", "1.99", refazer_selo=True)
    c = conferir(linhas)
    assert c["registros"][3]["estado"] == "ok" and c["registros"][4]["estado"] == "elo" and not c["inteiro"]


def test_apagar_e_trocar_de_lugar(tmp_path):
    linhas, _ = gravacao(tmp_path)
    assert conferir(linhas[:2] + linhas[3:])["primeiro_problema"] == 2
    assert conferir(linhas[:2] + [linhas[3], linhas[2]] + linhas[4:])["primeiro_problema"] == 2


def test_cortar_o_fim_some_com_o_fecho_e_o_selo_final_nao_bate(tmp_path):
    linhas, selo = gravacao(tmp_path)
    c = conferir(linhas[:-2], selo_final=selo)
    assert not c["fechado"] and c["selo_final_bate"] is False and not c["inteiro"]
    assert conferir(linhas[:-2])["problemas"] == []   # sem o selo guardado, só dá pra ver que falta o fecho


def test_gravacao_refeita_inteira_so_o_selo_guardado_pega(tmp_path):
    linhas, selo = gravacao(tmp_path)
    (tmp_path / "outra").mkdir()
    falsas, _ = gravacao(tmp_path / "outra", n=4)
    assert conferir(falsas)["inteiro"]
    assert not conferir(falsas, selo_final=selo)["inteiro"]


def test_com_chave(tmp_path):
    linhas, _ = gravacao(tmp_path, chave=b"segredo")
    assert conferir(linhas, chave=b"segredo")["inteiro"]
    sem = conferir(linhas)
    assert sem["selos_conferidos"] is False and sem["problemas"] == []
    assert conferir(linhas, chave=b"outra")["problemas"] == list(range(7))
    # sem a chave, refazer o selo não funciona: o registro mexido aparece para quem tem a chave
    linhas[3] = trocar(linhas[3], "19.9", "1.99", refazer_selo=True)
    assert conferir(linhas, chave=b"segredo")["registros"][3]["estado"] == "alterado"


def test_linha_estranha(tmp_path):
    linhas, _ = gravacao(tmp_path)
    c = conferir(linhas[:2] + ["isso não é um registro\n"] + linhas[2:])
    assert c["registros"][2]["estado"] == "ilegivel" and c["registros"][3]["estado"] == "elo"


def test_nao_grava_por_cima(tmp_path):
    gravacao(tmp_path)
    with pytest.raises(FileExistsError):
        Diario(str(tmp_path / "s.jsonl"))

# Caixa-preta

A caixa-preta dos agentes de IA. Ela fica entre a IA e o servidor MCP, grava cada mensagem, prende um registro no outro e deixa rever a sessão. Se alguém mexer na gravação depois, aparece.

**[Abrir e rever uma sessão gravada](https://mandelli05.github.io/caixa-preta/)**

![A página: o casco laranja com o nome em estêncil, o laudo da gravação e a fita com as chamadas da sessão.](img/capa.png)

## Por que existe

Quando um agente de IA muda um preço ou a situação de um pedido, alguém vai perguntar depois: o que ele fez, a que horas, com que dado, e quem autorizou?

Log comum responde mal. Fica espalhado, qualquer um edita sem deixar marca, e costuma guardar senha e CPF junto.

## Usar

```
pip install git+https://github.com/mandelli05/caixa-preta
```

Coloque a caixa-preta na frente do comando do servidor MCP. Se o comando era `mcp-tray --demo`, fica assim:

```
caixa-preta gravar --em gravacoes/ -- mcp-tray --demo
```

Na configuração de um cliente MCP:

```json
{
  "mcpServers": {
    "tray": {
      "command": "caixa-preta",
      "args": ["gravar", "--em", "/home/voce/gravacoes/", "--", "mcp-tray", "--demo"]
    }
  }
}
```

Quando `--em` é uma pasta, cada sessão ganha um arquivo novo, com data e hora no nome. Quando é um arquivo, ele não pode existir: a caixa-preta nunca grava por cima.

Depois:

```
caixa-preta verificar gravacoes/sessao-20261229-160237-4711.jsonl
caixa-preta resumo gravacoes/sessao-20261229-160237-4711.jsonl
```

`verificar` sai com código 0 quando a gravação está inteira e 1 quando não confere. `resumo` mostra as chamadas:

```
    2.12s  mudar_preco(produto_id=103, preco=17.9, motivo="promoção de fim de mês")  ok  2617 ms
    2.13s    perguntou a uma pessoa: accept
    5.44s  mudar_preco(produto_id=104, preco=9.9, motivo="igualar o preço do concorrente")  ERRO  7 ms
```

## Como funciona

A IA e o servidor conversam pela entrada e saída padrão, uma mensagem JSON por linha. A caixa-preta lê a linha, grava e só então entrega. Se não der pra gravar, ela derruba o servidor: nada passa sem registro.

Cada linha da gravação é assim:

```json
{"selo":"5061be26…","corpo":{"n":8,"ms":2125,"quando":"2026-12-29T16:03:46.021+00:00","de":"cliente","msg":{…},"anterior":"75eefa54…"}}
```

O selo é o SHA-256 do texto do corpo, letra por letra, do jeito que está na linha. E cada corpo guarda o selo do registro de cima. Como a conta é feita em cima do texto gravado, o Python e o JavaScript da página chegam sempre no mesmo resultado, sem precisar escrever o JSON de novo.

| Se alguém | Aparece? |
|---|---|
| muda um texto num registro | Sim, no próprio registro: o selo não bate |
| muda e refaz o selo daquele registro | Sim, no registro de baixo: ele guarda o selo antigo |
| apaga, coloca ou troca registros de lugar | Sim, o elo quebra |
| corta o fim da gravação | Sim, falta o registro de fecho |
| reescreve a gravação inteira, refazendo todos os selos | Só se você guardou o selo final fora, ou gravou com chave |

No fim da gravação a caixa-preta mostra o selo final. Guarde em outro lugar, num chamado ou num e-mail, e confira com `caixa-preta verificar arquivo --selo ...`.

### Com chave

```
CAIXA_PRETA_CHAVE=... caixa-preta gravar --chave-env CAIXA_PRETA_CHAVE --em gravacoes/ -- mcp-tray --demo
```

O selo passa a ser um HMAC. Sem a chave, ninguém consegue refazer um selo, nem reescrevendo a gravação inteira. A chave vem de uma variável de ambiente e nunca vai para o arquivo.

### O que não fica gravado

A mensagem segue inteira para o servidor. Só a cópia que vai para a gravação é que passa pela máscara:

- valor de campo chamado senha, token, secret, api_key, authorization, cookie ou cvv
- CPF e número de cartão, quando os dígitos conferem
- e-mail, telefone e token depois de `Bearer`

Com `--sem-mascara` ela grava tudo como veio.

## A sessão de exemplo

`exemplo/sessao.jsonl` é uma gravação de verdade, com 29 registros. Um cliente MCP de teste, com roteiro fixo, conversa com o [mcp-tray](https://github.com/mandelli05/mcp-tray) e a loja de mentira dele. Não tem IA decidindo nada ali: é para a gravação contar sempre a mesma história.

Nela, o agente muda um preço e uma pessoa autoriza, tenta outro preço e o servidor barra, tenta mudar um pedido e a pessoa diz não. O e-mail e o telefone da cliente, que o agente escreveu no motivo, entraram na gravação como `«e-mail»` e `«telefone»`.

Para gravar de novo: `python exemplo/gravar_exemplo.py`, com o mcp-tray instalado.

## Testes

```
pip install -e ".[testes]"
pytest -q        # 22 testes
npm test         # 5 testes
```

Os testes em Python cobrem a corrente, a máscara e o gravador de ponta a ponta, com um servidor de mentira: o que sai pelo gravador é comparado byte por byte com o que sai sem ele. Os testes em JavaScript conferem a mesma gravação com o código da página, e um deles compara o resumo do JavaScript com o do Python.

## Limites

- Ela só grava. Não impede a IA de fazer nada: quem barra é o servidor.
- Só funciona com servidores MCP que conversam pela entrada e saída padrão. Os que usam HTTP ficam de fora.
- Quem tem a chave, ou quem reescreve tudo antes de você guardar o selo final, consegue forjar uma gravação.
- A máscara procura padrões conhecidos. Um dado sensível escrito de outro jeito pode passar. Confira antes de mandar uma gravação para alguém.
- Ainda não rodou em produção. Foi testada com o mcp-tray e com o servidor de mentira dos testes.

## O que tem em cada pasta

| Pasta | O que é |
|---|---|
| `caixa_preta/` | o gravador, a corrente de selos, a máscara, o resumo e os comandos |
| `js/` | a conferência e o resumo em JavaScript, e a página |
| `exemplo/` | a sessão gravada, o resumo dela e o roteiro que gravou |
| `testes/` | os testes em Python e em JavaScript |

## Licença

MIT. As fontes Big Shoulders Stencil e IBM Plex vêm com a licença OFL, na pasta `fontes/`.

Feito por **Matheus Mandelli**, engenheiro de IA · [LinkedIn](https://www.linkedin.com/in/matheusmandelli) · [Portfólio](https://mandelli05.github.io)

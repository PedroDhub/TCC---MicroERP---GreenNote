
from datetime import datetime, timedelta
from src.auditoria import registrar_acao
from src.cadastros import buscar_produto
from src.db import consultar, transacao

FORMAS_PAGAMENTO = ["dinheiro", "pix", "debito", "credito", "crediario"]


def _aplicar_movimentacao_estoque(cursor, id_produto, tipo, quantidade, origem, id_origem=None, observacao=None):
    delta = quantidade if tipo == "entrada" else -quantidade
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?", (delta, id_produto))
    cursor.execute(
        """INSERT INTO movimentacoes_estoque
           (produto_id, tipo, quantidade, origem, origem_id, data, observacao)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (id_produto, tipo, quantidade, origem, id_origem, agora, observacao),
    )


# Mov manual do estoque

def registrar_movimentacao_estoque(id_produto, tipo, quantidade, observacao=None, usuario=None):
    if tipo not in ("entrada", "saida"):
        raise ValueError("Tipo de movimentação inválido.")
    if quantidade <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")

    produto = buscar_produto(id_produto)
    if not produto:
        raise ValueError("Produto não encontrado.")
    if tipo == "saida" and int(produto["estoque_atual"]) < quantidade:
        raise ValueError(f"Estoque insuficiente para saída. Disponível: {produto['estoque_atual']}.")

    observacao = observacao.strip() if observacao and observacao.strip() else None
    acao = "Registrou entrada no estoque" if tipo == "entrada" else "Registrou saída no estoque"

    with transacao() as cursor:
        _aplicar_movimentacao_estoque(cursor, id_produto, tipo, quantidade, "movimentacao_manual", observacao=observacao)
        id_movimentacao = cursor.lastrowid
        registrar_acao(cursor, usuario, acao, produto["nome"], quantidade)
    return id_movimentacao


def listar_movimentacoes_estoque(limite=200):
    return consultar(
        """SELECT m.id, m.data, p.nome AS produto_nome, m.tipo, m.quantidade, m.origem, m.observacao
           FROM movimentacoes_estoque m
           JOIN produtos p ON p.id = m.produto_id
           ORDER BY m.id DESC
           LIMIT ?""",
        (limite,),
    )


# Vendas

def registrar_venda(data, forma_pagamento, itens, id_cliente=None, observacao=None, dias_prazo_crediario=30, usuario=None):
    if not itens:
        raise ValueError("A venda precisa ter ao menos um item.")
    if forma_pagamento not in FORMAS_PAGAMENTO:
        raise ValueError(f"Forma de pagamento inválida: {forma_pagamento}")
    if forma_pagamento == "crediario" and id_cliente is None:
        raise ValueError("Venda no crediário exige um cliente associado.")

    qtd_por_produto = {}
    for item in itens:
        id_produto = int(item["produto_id"])
        qtd_por_produto[id_produto] = qtd_por_produto.get(id_produto, 0) + int(item["quantidade"])

    faltas = []
    for id_produto, qtd_solicitada in qtd_por_produto.items():
        produto = buscar_produto(id_produto)
        if not produto:
            raise ValueError(f"Produto {id_produto} não encontrado.")
        disponivel = int(produto["estoque_atual"])
        if disponivel < qtd_solicitada:
            faltas.append(f"- {produto['nome']}: disponível {disponivel}, solicitado {qtd_solicitada}")
    if faltas:
        raise ValueError("Estoque insuficiente:\n" + "\n".join(faltas))

    valor_total = round(sum(item["quantidade"] * item["preco_unitario"] for item in itens), 2)
    data_texto = data.strftime("%Y-%m-%d %H:%M:%S")
    id_funcionario = usuario["id"] if usuario else None

    with transacao() as cursor:
        cursor.execute(
            """INSERT INTO vendas (data, cliente_id, funcionario_id, forma_pagamento, valor_total, observacao)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (data_texto, id_cliente, id_funcionario, forma_pagamento, valor_total, observacao),
        )
        id_venda = cursor.lastrowid

        total_pecas = 0
        for item in itens:
            cursor.execute(
                "INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (id_venda, item["produto_id"], item["quantidade"], item["preco_unitario"]),
            )
            _aplicar_movimentacao_estoque(cursor, item["produto_id"], "saida", item["quantidade"], "venda", id_venda)
            total_pecas += int(item["quantidade"])

        if forma_pagamento == "crediario":
            vencimento = (data + timedelta(days=dias_prazo_crediario)).strftime("%Y-%m-%d")
            cursor.execute(
                "INSERT INTO contas_receber (cliente_id, venda_id, valor, vencimento, status) VALUES (?, ?, ?, ?, 'pendente')",
                (id_cliente, id_venda, valor_total, vencimento),
            )
        else:
            cursor.execute(
                "INSERT INTO movimentacoes_financeiras (tipo, valor, origem, origem_id, data, descricao) VALUES ('entrada', ?, 'venda', ?, ?, ?)",
                (valor_total, id_venda, data_texto, f"Venda #{id_venda}"),
            )

        registrar_acao(cursor, usuario, "Registrou venda", f"Venda #{id_venda}", total_pecas)
    return id_venda


def listar_vendas_por_periodo(data_inicio, data_fim):
    return consultar(
        """SELECT v.*, c.nome AS cliente_nome, f.nome AS funcionario_nome
           FROM vendas v
           LEFT JOIN clientes c ON c.id = v.cliente_id
           LEFT JOIN funcionarios f ON f.id = v.funcionario_id
           WHERE DATE(v.data) BETWEEN ? AND ?
           ORDER BY v.data DESC""",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d")),
    )

# Serviços

def registrar_servico(data, descricao, valor, id_cliente=None, usuario=None):
    descricao = (descricao or "").strip()
    if not descricao:
        raise ValueError("Descrição do serviço é obrigatória.")
    if valor <= 0:
        raise ValueError("Valor do serviço deve ser maior que zero.")

    data_texto = data.strftime("%Y-%m-%d %H:%M:%S")
    id_funcionario = usuario["id"] if usuario else None

    with transacao() as cursor:
        cursor.execute(
            "INSERT INTO servicos (data, descricao, valor, cliente_id, funcionario_id) VALUES (?, ?, ?, ?, ?)",
            (data_texto, descricao, valor, id_cliente, id_funcionario),
        )
        id_servico = cursor.lastrowid
        cursor.execute(
            "INSERT INTO movimentacoes_financeiras (tipo, valor, origem, origem_id, data, descricao) VALUES ('entrada', ?, 'servico', ?, ?, ?)",
            (valor, id_servico, data_texto, f"Serviço #{id_servico}: {descricao}"),
        )
        registrar_acao(cursor, usuario, "Registrou serviço", descricao)
    return id_servico


def listar_servicos_por_periodo(data_inicio, data_fim):
    return consultar(
        """SELECT s.*, c.nome AS cliente_nome, f.nome AS funcionario_nome
           FROM servicos s
           LEFT JOIN clientes c ON c.id = s.cliente_id
           LEFT JOIN funcionarios f ON f.id = s.funcionario_id
           WHERE DATE(s.data) BETWEEN ? AND ?
           ORDER BY s.data DESC""",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d")),
    )

"""Controle financeiro: Contas a Receber, Contas a Pagar e Fluxo de Caixa."""

from datetime import datetime
from src.auditoria import registrar_acao
from src.db import consultar, consultar_um, transacao


# Contas a receber

def criar_conta_receber(id_cliente, valor, vencimento, id_venda=None, usuario=None):
    if valor <= 0:
        raise ValueError("O valor da conta deve ser maior que zero.")

    with transacao() as cursor:
        cursor.execute(
            "INSERT INTO contas_receber (cliente_id, venda_id, valor, vencimento, status) VALUES (?, ?, ?, ?, 'pendente')",
            (id_cliente, id_venda, valor, vencimento.strftime("%Y-%m-%d")),
        )
        id_conta = cursor.lastrowid
        registrar_acao(cursor, usuario, "Criou conta a receber", f"Conta a Receber #{id_conta}")
    return id_conta


def listar_contas_receber(data_inicio, data_fim, apenas_pendentes=False):
    filtro = "AND cr.status = 'pendente'" if apenas_pendentes else ""
    return consultar(
        f"""SELECT cr.*, c.nome AS cliente_nome
           FROM contas_receber cr
           JOIN clientes c ON c.id = cr.cliente_id
           WHERE cr.vencimento BETWEEN ? AND ? {filtro}
           ORDER BY cr.vencimento""",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d")),
    )


def quitar_conta_receber(id_conta, usuario=None):
    conta = consultar_um("SELECT * FROM contas_receber WHERE id = ?", (id_conta,))
    if not conta:
        raise ValueError(f"Conta a receber #{id_conta} não encontrada.")
    if conta["status"] == "pago":
        raise ValueError("Esta conta já está paga.")

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with transacao() as cursor:
        cursor.execute("UPDATE contas_receber SET status = 'pago', data_pagamento = ? WHERE id = ?", (agora, id_conta))
        cursor.execute(
            "INSERT INTO movimentacoes_financeiras (tipo, valor, origem, origem_id, data, descricao) VALUES ('entrada', ?, 'conta_receber', ?, ?, ?)",
            (conta["valor"], id_conta, agora, f"Recebimento conta #{id_conta}"),
        )
        registrar_acao(cursor, usuario, "Quitou conta a receber", f"Conta a Receber #{id_conta}")


# Contas a pagar

def criar_conta_pagar(valor, vencimento, id_fornecedor=None, usuario=None):
    if valor <= 0:
        raise ValueError("O valor da conta deve ser maior que zero.")

    with transacao() as cursor:
        cursor.execute(
            "INSERT INTO contas_pagar (fornecedor_id, valor, vencimento, status) VALUES (?, ?, ?, 'pendente')",
            (id_fornecedor, valor, vencimento.strftime("%Y-%m-%d")),
        )
        id_conta = cursor.lastrowid
        registrar_acao(cursor, usuario, "Criou conta a pagar", f"Conta a Pagar #{id_conta}")
    return id_conta


def listar_contas_pagar(data_inicio, data_fim, apenas_pendentes=False):
    filtro = "AND cp.status = 'pendente'" if apenas_pendentes else ""
    return consultar(
        f"""SELECT cp.*, f.nome AS fornecedor_nome
           FROM contas_pagar cp
           LEFT JOIN fornecedores f ON f.id = cp.fornecedor_id
           WHERE cp.vencimento BETWEEN ? AND ? {filtro}
           ORDER BY cp.vencimento""",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d")),
    )


def quitar_conta_pagar(id_conta, usuario=None):
    conta = consultar_um("SELECT * FROM contas_pagar WHERE id = ?", (id_conta,))
    if not conta:
        raise ValueError(f"Conta a pagar #{id_conta} não encontrada.")
    if conta["status"] == "pago":
        raise ValueError("Esta conta já está paga.")

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with transacao() as cursor:
        cursor.execute("UPDATE contas_pagar SET status = 'pago', data_pagamento = ? WHERE id = ?", (agora, id_conta))
        cursor.execute(
            "INSERT INTO movimentacoes_financeiras (tipo, valor, origem, origem_id, data, descricao) VALUES ('saida', ?, 'conta_pagar', ?, ?, ?)",
            (conta["valor"], id_conta, agora, f"Pagamento conta #{id_conta}"),
        )
        registrar_acao(cursor, usuario, "Quitou conta a pagar", f"Conta a Pagar #{id_conta}")


# Fluxo de caixa

def fluxo_caixa_por_periodo(data_inicio, data_fim):
    movimentacoes = consultar(
        "SELECT * FROM movimentacoes_financeiras WHERE DATE(data) BETWEEN ? AND ? ORDER BY data",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d")),
    )
    entradas = round(sum(float(m["valor"]) for m in movimentacoes if m["tipo"] == "entrada"), 2)
    saidas = round(sum(float(m["valor"]) for m in movimentacoes if m["tipo"] == "saida"), 2)
    return {
        "movimentacoes": movimentacoes,
        "total_entradas": entradas,
        "total_saidas": saidas,
        "saldo": round(entradas - saidas, 2),
    }

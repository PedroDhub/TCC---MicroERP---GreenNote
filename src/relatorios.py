from src.cadastros import listar_estoque_baixo
from src.db import consultar
from src.financeiro import fluxo_caixa_por_periodo, listar_contas_pagar, listar_contas_receber
from src.operacoes import listar_servicos_por_periodo, listar_vendas_por_periodo


def relatorio_estoque_minimo():
    return listar_estoque_baixo()

def relatorio_contas_receber(data_inicio, data_fim):
    return listar_contas_receber(data_inicio, data_fim, apenas_pendentes=True)


def relatorio_contas_pagar(data_inicio, data_fim):
    return listar_contas_pagar(data_inicio, data_fim, apenas_pendentes=True)


def relatorio_fluxo_caixa(data_inicio, data_fim):
    return fluxo_caixa_por_periodo(data_inicio, data_fim)


def relatorio_total_vendas(data_inicio, data_fim):
    vendas = listar_vendas_por_periodo(data_inicio, data_fim)
    total = round(sum(float(v["valor_total"]) for v in vendas), 2)
    return {"vendas": vendas, "total": total, "quantidade": len(vendas)}


def relatorio_total_servicos(data_inicio, data_fim):
    servicos = listar_servicos_por_periodo(data_inicio, data_fim)
    total = round(sum(float(s["valor"]) for s in servicos), 2)
    return {"servicos": servicos, "total": total, "quantidade": len(servicos)}


def relatorio_lucro_bruto_produto(data_inicio, data_fim):
    return consultar(
        """SELECT p.id, p.nome,
                  SUM(vi.quantidade * vi.preco_unitario) AS receita,
                  SUM(vi.quantidade * p.preco_custo) AS custo,
                  SUM(vi.quantidade * (vi.preco_unitario - p.preco_custo)) AS lucro_bruto
           FROM venda_itens vi
           JOIN vendas v ON v.id = vi.venda_id
           JOIN produtos p ON p.id = vi.produto_id
           WHERE DATE(v.data) BETWEEN ? AND ?
           GROUP BY p.id, p.nome
           ORDER BY lucro_bruto DESC""",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d")),
    )


def relatorio_lucro_liquido(data_inicio, data_fim):
    fluxo = fluxo_caixa_por_periodo(data_inicio, data_fim)
    return {
        "total_entradas": fluxo["total_entradas"],
        "total_saidas": fluxo["total_saidas"],
        "lucro_liquido": fluxo["saldo"],
    }


def relatorio_produtos_mais_vendidos(data_inicio, data_fim, limite=10):
    return consultar(
        """SELECT p.id, p.nome, SUM(vi.quantidade) AS total_vendido
           FROM venda_itens vi
           JOIN vendas v ON v.id = vi.venda_id
           JOIN produtos p ON p.id = vi.produto_id
           WHERE DATE(v.data) BETWEEN ? AND ?
           GROUP BY p.id, p.nome
           ORDER BY total_vendido DESC
           LIMIT ?""",
        (data_inicio.strftime("%Y-%m-%d"), data_fim.strftime("%Y-%m-%d"), limite),
    )

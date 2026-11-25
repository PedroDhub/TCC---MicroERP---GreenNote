from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from src.auditoria import listar_historico
from src.cadastros import listar_clientes, listar_fornecedores
from src.financeiro import (
    criar_conta_pagar,
    criar_conta_receber,
    listar_contas_pagar,
    listar_contas_receber,
    quitar_conta_pagar,
    quitar_conta_receber,
)
from src.relatorios import (
    relatorio_contas_pagar,
    relatorio_contas_receber,
    relatorio_estoque_minimo,
    relatorio_fluxo_caixa,
    relatorio_lucro_bruto_produto,
    relatorio_lucro_liquido,
    relatorio_produtos_mais_vendidos,
    relatorio_total_servicos,
    relatorio_total_vendas,
)
from src.ui.utils import (
    criar_campo_data,
    criar_campo_valor,
    criar_tabela,
    data_qt_para_date,
    id_linha_selecionada,
    preencher_combo,
    preencher_tabela,
)


#conta a pagar e receber
class _ContasBaseSubTab(QWidget):
    TITULO_ENTIDADE = ""
    COLUNAS = []

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        formulario = QHBoxLayout()
        formulario.addWidget(QLabel(f"{self.TITULO_ENTIDADE}:"))
        self.combo_entidade = QComboBox()
        self.combo_entidade.setMinimumWidth(180)
        formulario.addWidget(self.combo_entidade)

        formulario.addWidget(QLabel("Valor:"))
        self.campo_valor = criar_campo_valor(largura_min=150)
        formulario.addWidget(self.campo_valor)

        formulario.addWidget(QLabel("Vencimento:"))
        self.campo_vencimento = criar_campo_data()
        formulario.addWidget(self.campo_vencimento)

        botao_criar = QPushButton("Nova Conta")
        botao_criar.clicked.connect(self.criar)
        formulario.addWidget(botao_criar)
        layout.addLayout(formulario)

        periodo = QHBoxLayout()
        periodo.addWidget(QLabel("De:"))
        self.campo_inicio = criar_campo_data(QDate.currentDate().addMonths(-1))
        periodo.addWidget(self.campo_inicio)

        periodo.addWidget(QLabel("Até:"))
        self.campo_fim = criar_campo_data(QDate.currentDate().addMonths(1))
        periodo.addWidget(self.campo_fim)

        botao_buscar = QPushButton("Buscar")
        botao_buscar.clicked.connect(self.carregar)
        periodo.addWidget(botao_buscar)
        layout.addLayout(periodo)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)

        botao_quitar = QPushButton("Quitar Conta Selecionada")
        botao_quitar.clicked.connect(self.quitar)
        layout.addWidget(botao_quitar)

        self._carregar_combo()
        self.carregar()

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar_combo()
        self.carregar()


class ContasReceberSubTab(_ContasBaseSubTab):
    TITULO_ENTIDADE = "Cliente"
    COLUNAS = ["ID", "Cliente", "Valor", "Vencimento", "Status"]

    def _carregar_combo(self):
        preencher_combo(self.combo_entidade, listar_clientes(), "nome", incluir_vazio=False)

    def criar(self):
        cliente = self.combo_entidade.currentData()
        if not cliente:
            QMessageBox.warning(self, "Aviso", "Cadastre um cliente primeiro.")
            return
        try:
            criar_conta_receber(
                cliente["id"],
                self.campo_valor.value(),
                data_qt_para_date(self.campo_vencimento.date()),
                usuario=self.usuario,
            )
            QMessageBox.information(self, "Sucesso", "Conta a receber criada.")
            self.campo_valor.setValue(0)
            self.carregar()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))

    def carregar(self):
        contas = listar_contas_receber(
            data_qt_para_date(self.campo_inicio.date()),
            data_qt_para_date(self.campo_fim.date()),
        )
        linhas = [[c["id"], c["cliente_nome"], f"{float(c['valor']):.2f}", c["vencimento"], c["status"]] for c in contas]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def quitar(self):
        id_conta = id_linha_selecionada(self.tabela, "Selecione uma conta.")
        if id_conta is None:
            return
        try:
            quitar_conta_receber(id_conta, usuario=self.usuario)
            QMessageBox.information(self, "Sucesso", "Conta quitada. Entrada financeira registrada.")
            self.carregar()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))


class ContasPagarSubTab(_ContasBaseSubTab):
    TITULO_ENTIDADE = "Fornecedor"
    COLUNAS = ["ID", "Fornecedor", "Valor", "Vencimento", "Status"]

    def _carregar_combo(self):
        preencher_combo(self.combo_entidade, listar_fornecedores(), "nome", incluir_vazio=True)

    def criar(self):
        fornecedor = self.combo_entidade.currentData()
        id_fornecedor = fornecedor["id"] if fornecedor else None
        try:
            criar_conta_pagar(
                self.campo_valor.value(),
                data_qt_para_date(self.campo_vencimento.date()),
                id_fornecedor=id_fornecedor,
                usuario=self.usuario,
            )
            QMessageBox.information(self, "Sucesso", "Conta a pagar criada.")
            self.campo_valor.setValue(0)
            self.carregar()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))

    def carregar(self):
        contas = listar_contas_pagar(
            data_qt_para_date(self.campo_inicio.date()),
            data_qt_para_date(self.campo_fim.date()),
        )
        linhas = [
            [c["id"], c["fornecedor_nome"] or "-", f"{float(c['valor']):.2f}", c["vencimento"], c["status"]]
            for c in contas
        ]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def quitar(self):
        id_conta = id_linha_selecionada(self.tabela, "Selecione uma conta.")
        if id_conta is None:
            return
        try:
            quitar_conta_pagar(id_conta, usuario=self.usuario)
            QMessageBox.information(self, "Sucesso", "Conta quitada. Saída financeira registrada.")
            self.carregar()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))


class FinanceiroTab(QWidget):
    def __init__(self, usuario, pode_receber=True, pode_pagar=True):
        super().__init__()
        layout = QVBoxLayout(self)
        sub_abas = QTabWidget()
        if pode_receber:
            sub_abas.addTab(ContasReceberSubTab(usuario), "Contas a Receber")
        if pode_pagar:
            sub_abas.addTab(ContasPagarSubTab(usuario), "Contas a Pagar")
        layout.addWidget(sub_abas)

# relatorios
RELATORIOS = [
    "Estoque mínimo",
    "Contas a receber por vencimento",
    "Contas a pagar por vencimento",
    "Fluxo de caixa por período",
    "Total de vendas por período",
    "Total de serviços por período",
    "Lucro bruto por produto",
    "Lucro líquido",
    "Produtos mais vendidos",
]


class RelatoriosTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        topo = QHBoxLayout()
        topo.addWidget(QLabel("Relatório:"))
        self.combo_relatorio = QComboBox()
        self.combo_relatorio.addItems(RELATORIOS)
        self.combo_relatorio.setMinimumWidth(220)
        topo.addWidget(self.combo_relatorio)

        topo.addWidget(QLabel("De:"))
        self.campo_inicio = criar_campo_data(QDate.currentDate().addMonths(-1))
        topo.addWidget(self.campo_inicio)

        topo.addWidget(QLabel("Até:"))
        self.campo_fim = criar_campo_data()
        topo.addWidget(self.campo_fim)

        botao_gerar = QPushButton("Gerar Relatório")
        botao_gerar.clicked.connect(self.gerar)
        topo.addWidget(botao_gerar)
        layout.addLayout(topo)

        self.rotulo_resumo = QLabel("")
        self.rotulo_resumo.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.rotulo_resumo)

        self.tabela = criar_tabela([])
        layout.addWidget(self.tabela)

    def gerar(self):
        nome = self.combo_relatorio.currentText()
        data_inicio = data_qt_para_date(self.campo_inicio.date())
        data_fim = data_qt_para_date(self.campo_fim.date())
        self.rotulo_resumo.setText("")

        if nome == "Estoque mínimo":
            dados = relatorio_estoque_minimo()
            linhas = [[p["id"], p["nome"], p["fornecedor_nome"], p["estoque_atual"], p["estoque_minimo"]] for p in dados]
            preencher_tabela(self.tabela, ["ID", "Nome", "Fornecedor", "Estoque Atual", "Estoque Mínimo"], linhas)

        elif nome == "Contas a receber por vencimento":
            dados = relatorio_contas_receber(data_inicio, data_fim)
            linhas = [[c["id"], c["cliente_nome"], f"{float(c['valor']):.2f}", c["vencimento"], c["status"]] for c in dados]
            preencher_tabela(self.tabela, ["ID", "Cliente", "Valor", "Vencimento", "Status"], linhas)

        elif nome == "Contas a pagar por vencimento":
            dados = relatorio_contas_pagar(data_inicio, data_fim)
            linhas = [[c["id"], c["fornecedor_nome"] or "-", f"{float(c['valor']):.2f}", c["vencimento"], c["status"]] for c in dados]
            preencher_tabela(self.tabela, ["ID", "Fornecedor", "Valor", "Vencimento", "Status"], linhas)

        elif nome == "Fluxo de caixa por período":
            resultado = relatorio_fluxo_caixa(data_inicio, data_fim)
            self.rotulo_resumo.setText(
                f"Entradas: R$ {resultado['total_entradas']:.2f}  |  "
                f"Saídas: R$ {resultado['total_saidas']:.2f}  |  "
                f"Saldo: R$ {resultado['saldo']:.2f}"
            )
            linhas = [
                [m["data"], m["tipo"], m["origem"], f"{float(m['valor']):.2f}", m["descricao"] or ""]
                for m in resultado["movimentacoes"]
            ]
            preencher_tabela(self.tabela, ["Data", "Tipo", "Origem", "Valor", "Descrição"], linhas)

        elif nome == "Total de vendas por período":
            resultado = relatorio_total_vendas(data_inicio, data_fim)
            self.rotulo_resumo.setText(
                f"Total vendido: R$ {resultado['total']:.2f}  |  Quantidade de vendas: {resultado['quantidade']}"
            )
            linhas = [
                [v["id"], v["data"], v["cliente_nome"] or "-", v["funcionario_nome"] or "-", v["forma_pagamento"], f"{float(v['valor_total']):.2f}"]
                for v in resultado["vendas"]
            ]
            preencher_tabela(self.tabela, ["ID", "Data", "Cliente", "Funcionário", "Pagamento", "Valor"], linhas)

        elif nome == "Total de serviços por período":
            resultado = relatorio_total_servicos(data_inicio, data_fim)
            self.rotulo_resumo.setText(
                f"Total em serviços: R$ {resultado['total']:.2f}  |  Quantidade: {resultado['quantidade']}"
            )
            linhas = [
                [s["id"], s["data"], s["descricao"], s["cliente_nome"] or "-", s["funcionario_nome"] or "-", f"{float(s['valor']):.2f}"]
                for s in resultado["servicos"]
            ]
            preencher_tabela(self.tabela, ["ID", "Data", "Descrição", "Cliente", "Funcionário", "Valor"], linhas)

        elif nome == "Lucro bruto por produto":
            dados = relatorio_lucro_bruto_produto(data_inicio, data_fim)
            linhas = [
                [d["id"], d["nome"], f"{float(d['receita']):.2f}", f"{float(d['custo']):.2f}", f"{float(d['lucro_bruto']):.2f}"]
                for d in dados
            ]
            preencher_tabela(self.tabela, ["ID", "Produto", "Receita", "Custo", "Lucro Bruto"], linhas)

        elif nome == "Lucro líquido":
            resultado = relatorio_lucro_liquido(data_inicio, data_fim)
            self.rotulo_resumo.setText(
                f"Entradas: R$ {resultado['total_entradas']:.2f}  |  "
                f"Saídas: R$ {resultado['total_saidas']:.2f}  |  "
                f"Lucro líquido: R$ {resultado['lucro_liquido']:.2f}"
            )
            preencher_tabela(self.tabela, [], [])

        elif nome == "Produtos mais vendidos":
            dados = relatorio_produtos_mais_vendidos(data_inicio, data_fim)
            linhas = [[d["id"], d["nome"], d["total_vendido"]] for d in dados]
            preencher_tabela(self.tabela, ["ID", "Produto", "Quantidade Vendida"], linhas)

# historico acoes
class HistoricoTab(QWidget):
    COLUNAS = ["ID", "Data/Hora", "Funcionário", "Ação", "Item Envolvido", "Qtd."]

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        topo = QHBoxLayout()
        topo.addWidget(QLabel("Registro automático de ações (somente leitura — não pode ser alterado ou excluído):"))
        botao_atualizar = QPushButton("Atualizar Histórico")
        botao_atualizar.clicked.connect(self.carregar)
        topo.addWidget(botao_atualizar)
        layout.addLayout(topo)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self.carregar()

    def showEvent(self, event):
        super().showEvent(event)
        self.carregar()

    def carregar(self):
        linhas = [
            [r["id"], r["data_hora"], r["funcionario_nome"], r["acao"], r["item_envolvido"], r["quantidade"]]
            for r in listar_historico()
        ]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

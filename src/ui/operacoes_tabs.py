from datetime import date
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from src.cadastros import listar_clientes, listar_produtos
from src.operacoes import (
    FORMAS_PAGAMENTO,
    listar_movimentacoes_estoque,
    listar_servicos_por_periodo,
    registrar_movimentacao_estoque,
    registrar_servico,
    registrar_venda,
)
from src.ui.utils import (
    criar_campo_data,
    criar_campo_qtd,
    criar_campo_valor,
    criar_tabela,
    data_qt_para_datetime,
    preencher_combo,
    preencher_tabela,
)


def _preencher_combo_produtos(combo):
    combo.clear()
    for produto in listar_produtos():
        combo.addItem(f"{produto['nome']} (estoque: {produto['estoque_atual']})", userData=produto)

#vendas
class VendasTab(QWidget):
    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        self.carrinho = []
        layout = QVBoxLayout(self)

        topo = QHBoxLayout()
        topo.addWidget(QLabel("Data:"))
        self.campo_data = criar_campo_data()
        topo.addWidget(self.campo_data)

        topo.addWidget(QLabel("Cliente:"))
        self.combo_cliente = QComboBox()
        self.combo_cliente.setMinimumWidth(180)
        topo.addWidget(self.combo_cliente)

        topo.addWidget(QLabel("Pagamento:"))
        self.combo_pagamento = QComboBox()
        self.combo_pagamento.addItems(FORMAS_PAGAMENTO)
        self.combo_pagamento.setMinimumWidth(120)
        topo.addWidget(self.combo_pagamento)
        layout.addLayout(topo)

        linha_item = QHBoxLayout()
        linha_item.addWidget(QLabel("Produto:"))
        self.combo_produto = QComboBox()
        self.combo_produto.setMinimumWidth(240)
        linha_item.addWidget(self.combo_produto)

        botao_atualizar = QPushButton("Atualizar Listas")
        botao_atualizar.clicked.connect(self._carregar_combos)
        linha_item.addWidget(botao_atualizar)

        linha_item.addWidget(QLabel("Qtd:"))
        self.campo_qtd = criar_campo_qtd(minimo=1, maximo=9999, largura_min=95)
        linha_item.addWidget(self.campo_qtd)

        botao_adicionar = QPushButton("Adicionar Item")
        botao_adicionar.clicked.connect(self.adicionar_item)
        linha_item.addWidget(botao_adicionar)
        layout.addLayout(linha_item)

        self.tabela = criar_tabela(["Produto", "Qtd", "Preço Unit.", "Subtotal"])
        layout.addWidget(self.tabela)

        rodape = QHBoxLayout()
        self.rotulo_total = QLabel("Total: R$ 0.00")
        self.rotulo_total.setStyleSheet("font-weight: bold; font-size: 13px;")
        rodape.addWidget(self.rotulo_total)

        botao_remover = QPushButton("Remover Item Selecionado")
        botao_remover.clicked.connect(self.remover_item)
        rodape.addWidget(botao_remover)

        botao_finalizar = QPushButton("Finalizar Venda")
        botao_finalizar.clicked.connect(self.finalizar_venda)
        rodape.addWidget(botao_finalizar)
        layout.addLayout(rodape)

        self._carregar_combos()

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar_combos()

    def _carregar_combos(self):
        _preencher_combo_produtos(self.combo_produto)
        preencher_combo(self.combo_cliente, listar_clientes(), "nome", incluir_vazio=True)

    def adicionar_item(self):
        produto = self.combo_produto.currentData()
        if not produto:
            QMessageBox.warning(self, "Aviso", "Cadastre um produto antes de vender.")
            return

        quantidade = self.campo_qtd.value()
        preco = float(produto["preco_venda"])
        self.carrinho.append({
            "produto_id": produto["id"],
            "nome": produto["nome"],
            "quantidade": quantidade,
            "preco_unitario": preco,
            "subtotal": round(quantidade * preco, 2),
        })
        self._atualizar_tabela()

    def remover_item(self):
        linha = self.tabela.currentRow()
        if linha >= 0:
            del self.carrinho[linha]
            self._atualizar_tabela()

    def _atualizar_tabela(self):
        linhas = [
            [item["nome"], item["quantidade"], f"{item['preco_unitario']:.2f}", f"{item['subtotal']:.2f}"]
            for item in self.carrinho
        ]
        preencher_tabela(self.tabela, ["Produto", "Qtd", "Preço Unit.", "Subtotal"], linhas)
        total = sum(item["subtotal"] for item in self.carrinho)
        self.rotulo_total.setText(f"Total: R$ {total:.2f}")

    def finalizar_venda(self):
        if not self.carrinho:
            QMessageBox.warning(self, "Aviso", "Adicione ao menos um item à venda.")
            return

        cliente = self.combo_cliente.currentData()
        id_cliente = cliente["id"] if cliente else None

        try:
            id_venda = registrar_venda(
                data=data_qt_para_datetime(self.campo_data.date()),
                forma_pagamento=self.combo_pagamento.currentText(),
                itens=self.carrinho,
                id_cliente=id_cliente,
                usuario=self.usuario,
            )
            QMessageBox.information(self, "Sucesso", f"Venda #{id_venda} registrada com sucesso.")
            self.carrinho.clear()
            self._atualizar_tabela()
            self._carregar_combos()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))


#servicos
class ServicosTab(QWidget):
    COLUNAS = ["ID", "Data", "Descrição", "Cliente", "Funcionário", "Valor"]

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        formulario = QHBoxLayout()
        formulario.addWidget(QLabel("Data:"))
        self.campo_data = criar_campo_data()
        formulario.addWidget(self.campo_data)

        formulario.addWidget(QLabel("Descrição:"))
        self.campo_descricao = QLineEdit()
        self.campo_descricao.setMinimumWidth(200)
        formulario.addWidget(self.campo_descricao)

        formulario.addWidget(QLabel("Valor:"))
        self.campo_valor = criar_campo_valor(largura_min=150)
        formulario.addWidget(self.campo_valor)

        formulario.addWidget(QLabel("Cliente:"))
        self.combo_cliente = QComboBox()
        self.combo_cliente.setMinimumWidth(150)
        formulario.addWidget(self.combo_cliente)

        botao_registrar = QPushButton("Registrar Serviço")
        botao_registrar.clicked.connect(self.registrar)
        formulario.addWidget(botao_registrar)
        layout.addLayout(formulario)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self._carregar_dados()

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar_dados()

    def _carregar_dados(self):
        preencher_combo(self.combo_cliente, listar_clientes(), "nome", incluir_vazio=True)
        servicos = listar_servicos_por_periodo(date(2000, 1, 1), date.today())
        linhas = [
            [
                s["id"],
                s["data"],
                s["descricao"],
                s["cliente_nome"] or "-",
                s["funcionario_nome"] or "-",
                f"{float(s['valor']):.2f}",
            ]
            for s in servicos
        ]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def registrar(self):
        cliente = self.combo_cliente.currentData()
        id_cliente = cliente["id"] if cliente else None

        try:
            id_servico = registrar_servico(
                data=data_qt_para_datetime(self.campo_data.date()),
                descricao=self.campo_descricao.text(),
                valor=self.campo_valor.value(),
                id_cliente=id_cliente,
                usuario=self.usuario,
            )
            QMessageBox.information(self, "Sucesso", f"Serviço #{id_servico} registrado.")
            self.campo_descricao.clear()
            self.campo_valor.setValue(0)
            self._carregar_dados()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))


#mov estoque
class EstoqueTab(QWidget):
    COLUNAS = ["ID", "Data/Hora", "Produto", "Tipo", "Quantidade", "Origem", "Observação"]

    def __init__(self, usuario, pode_movimentar=True):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        if pode_movimentar:
            formulario = QHBoxLayout()
            formulario.addWidget(QLabel("Produto:"))
            self.combo_produto = QComboBox()
            self.combo_produto.setMinimumWidth(220)
            formulario.addWidget(self.combo_produto)

            formulario.addWidget(QLabel("Tipo:"))
            self.combo_tipo = QComboBox()
            self.combo_tipo.addItems(["entrada", "saida"])
            self.combo_tipo.setMinimumWidth(100)
            formulario.addWidget(self.combo_tipo)

            formulario.addWidget(QLabel("Qtd:"))
            self.campo_qtd = criar_campo_qtd(minimo=1, maximo=999999, largura_min=105)
            formulario.addWidget(self.campo_qtd)

            formulario.addWidget(QLabel("Observação:"))
            self.campo_obs = QLineEdit()
            self.campo_obs.setPlaceholderText("Ex: Reposição de fornecedor / Perda")
            formulario.addWidget(self.campo_obs)

            botao_lancar = QPushButton("Registrar Movimentação")
            botao_lancar.clicked.connect(self.registrar)
            formulario.addWidget(botao_lancar)
            layout.addLayout(formulario)
        else:
            self.combo_produto = None
            layout.addWidget(QLabel("Modo consulta: este perfil visualiza o histórico e saldos de estoque."))

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self._carregar_dados()

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar_dados()

    def _carregar_dados(self):
        if self.combo_produto is not None:
            _preencher_combo_produtos(self.combo_produto)

        linhas = [
            [m["id"], m["data"], m["produto_nome"], m["tipo"], m["quantidade"], m["origem"], m["observacao"] or ""]
            for m in listar_movimentacoes_estoque()
        ]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def registrar(self):
        produto = self.combo_produto.currentData()
        if not produto:
            QMessageBox.warning(self, "Aviso", "Cadastre um produto antes de movimentar o estoque.")
            return
        try:
            registrar_movimentacao_estoque(
                id_produto=produto["id"],
                tipo=self.combo_tipo.currentText(),
                quantidade=self.campo_qtd.value(),
                observacao=self.campo_obs.text(),
                usuario=self.usuario,
            )
            QMessageBox.information(self, "Sucesso", "Movimentação de estoque registrada.")
            self.campo_obs.clear()
            self._carregar_dados()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))

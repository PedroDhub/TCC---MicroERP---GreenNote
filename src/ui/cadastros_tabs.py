"""Abas de cadastro: Produtos, Clientes, Fornecedores, Perfis, Cargos e Funcionários."""

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from src.cadastros import (
    MODULOS_PERMISSOES,
    atualizar_cargo,
    atualizar_cliente,
    atualizar_fornecedor,
    atualizar_funcionario,
    atualizar_perfil,
    atualizar_produto,
    buscar_cliente,
    buscar_fornecedor,
    buscar_perfil,
    buscar_produto,
    criar_cargo,
    criar_cliente,
    criar_fornecedor,
    criar_funcionario,
    criar_perfil,
    criar_produto,
    excluir_cargo,
    excluir_cliente,
    excluir_fornecedor,
    excluir_funcionario,
    excluir_perfil,
    excluir_produto,
    listar_cargos,
    listar_clientes,
    listar_fornecedores,
    listar_funcionarios,
    listar_perfis,
    listar_produtos,
)
from src.db import consultar_um
from src.ui.utils import (
    criar_campo_qtd,
    criar_campo_valor,
    criar_tabela,
    id_linha_selecionada,
    preencher_combo,
    preencher_tabela,
)


# ============================================================
# ABA: PRODUTOS (Fornecedor obrigatório, exclusão direta)
# ============================================================

class ProdutoDialog(QDialog):
    def __init__(self, parent=None, produto=None):
        super().__init__(parent)
        self.setWindowTitle("Produto")
        self.setMinimumWidth(420)
        formulario = QFormLayout(self)

        self.campo_nome = QLineEdit(produto["nome"] if produto else "")
        self.campo_descricao = QLineEdit(produto["descricao"] or "" if produto else "")
        self.campo_marca = QLineEdit(produto["marca"] or "" if produto else "")

        self.combo_fornecedor = QComboBox()
        preencher_combo(self.combo_fornecedor, listar_fornecedores(), "nome", incluir_vazio=False)
        if produto:
            for indice in range(self.combo_fornecedor.count()):
                item = self.combo_fornecedor.itemData(indice)
                if item and item["id"] == produto["fornecedor_id"]:
                    self.combo_fornecedor.setCurrentIndex(indice)
                    break

        self.campo_custo = criar_campo_valor(largura_min=180)
        self.campo_venda = criar_campo_valor(largura_min=180)
        self.campo_estoque = criar_campo_qtd(minimo=0, maximo=999999, largura_min=180)
        self.campo_minimo = criar_campo_qtd(minimo=0, maximo=999999, largura_min=180)

        if produto:
            self.campo_custo.setValue(float(produto["preco_custo"]))
            self.campo_venda.setValue(float(produto["preco_venda"]))
            self.campo_estoque.setValue(int(produto["estoque_atual"]))
            self.campo_estoque.setEnabled(False)
            self.campo_minimo.setValue(int(produto["estoque_minimo"]))

        formulario.addRow("Nome:", self.campo_nome)
        formulario.addRow("Descrição:", self.campo_descricao)
        formulario.addRow("Marca:", self.campo_marca)
        formulario.addRow("Fornecedor (obrigatório):", self.combo_fornecedor)
        formulario.addRow("Preço de custo:", self.campo_custo)
        formulario.addRow("Preço de venda:", self.campo_venda)
        formulario.addRow("Estoque inicial:", self.campo_estoque)
        formulario.addRow("Estoque mínimo:", self.campo_minimo)

        botoes = QHBoxLayout()
        salvar = QPushButton("Salvar")
        salvar.clicked.connect(self.accept)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        botoes.addWidget(salvar)
        botoes.addWidget(cancelar)
        formulario.addRow(botoes)

    def dados(self):
        fornecedor = self.combo_fornecedor.currentData()
        return {
            "nome": self.campo_nome.text(),
            "descricao": self.campo_descricao.text(),
            "marca": self.campo_marca.text(),
            "id_fornecedor": fornecedor["id"] if fornecedor else None,
            "preco_custo": self.campo_custo.value(),
            "preco_venda": self.campo_venda.value(),
            "estoque_inicial": self.campo_estoque.value(),
            "estoque_minimo": self.campo_minimo.value(),
        }


class ProdutosTab(QWidget):
    COLUNAS = ["ID", "Nome", "Fornecedor", "Marca", "Custo", "Venda", "Estoque", "Mínimo"]

    def __init__(self, usuario, pode_editar=True):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        botoes = QHBoxLayout()
        if pode_editar:
            botao_novo = QPushButton("Novo Produto")
            botao_novo.clicked.connect(self.novo)
            botoes.addWidget(botao_novo)

            botao_editar = QPushButton("Editar")
            botao_editar.clicked.connect(self.editar)
            botoes.addWidget(botao_editar)

            botao_excluir = QPushButton("Excluir")
            botao_excluir.clicked.connect(self.excluir)
            botoes.addWidget(botao_excluir)

        botao_atualizar = QPushButton("Atualizar Lista")
        botao_atualizar.clicked.connect(self.carregar)
        botoes.addWidget(botao_atualizar)
        layout.addLayout(botoes)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self.carregar()

    def showEvent(self, event):
        super().showEvent(event)
        self.carregar()

    def carregar(self):
        produtos = listar_produtos()
        linhas = [
            [
                p["id"],
                p["nome"],
                p["fornecedor_nome"],
                p["marca"] or "",
                f"{float(p['preco_custo']):.2f}",
                f"{float(p['preco_venda']):.2f}",
                p["estoque_atual"],
                p["estoque_minimo"],
            ]
            for p in produtos
        ]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

        for linha_indice, produto in enumerate(produtos):
            if int(produto["estoque_atual"]) < int(produto["estoque_minimo"]):
                self.tabela.item(linha_indice, 6).setForeground(QColor("red"))

    def novo(self):
        if not listar_fornecedores():
            QMessageBox.warning(
                self,
                "Fornecedor obrigatório",
                "Cadastre pelo menos um fornecedor na aba 'Fornecedores' antes de cadastrar produtos.",
            )
            return

        janela = ProdutoDialog(self)
        if janela.exec():
            dados = janela.dados()
            try:
                criar_produto(
                    nome=dados["nome"],
                    id_fornecedor=dados["id_fornecedor"],
                    preco_custo=dados["preco_custo"],
                    preco_venda=dados["preco_venda"],
                    estoque_inicial=dados["estoque_inicial"],
                    estoque_minimo=dados["estoque_minimo"],
                    marca=dados["marca"],
                    descricao=dados["descricao"],
                    usuario=self.usuario,
                )
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def editar(self):
        id_produto = id_linha_selecionada(self.tabela, "Selecione um produto na lista.")
        if id_produto is None:
            return
        janela = ProdutoDialog(self, produto=buscar_produto(id_produto))
        if janela.exec():
            dados = janela.dados()
            try:
                atualizar_produto(
                    id_produto=id_produto,
                    nome=dados["nome"],
                    id_fornecedor=dados["id_fornecedor"],
                    preco_custo=dados["preco_custo"],
                    preco_venda=dados["preco_venda"],
                    estoque_minimo=dados["estoque_minimo"],
                    marca=dados["marca"],
                    descricao=dados["descricao"],
                    usuario=self.usuario,
                )
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def excluir(self):
        id_produto = id_linha_selecionada(self.tabela, "Selecione um produto na lista.")
        if id_produto is None:
            return
        if QMessageBox.question(self, "Confirmar", "Deseja excluir definitivamente este produto?") == QMessageBox.Yes:
            try:
                excluir_produto(id_produto, usuario=self.usuario)
                QMessageBox.information(self, "Sucesso", "Produto excluído com sucesso.")
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))


# ============================================================
# ABA: CLIENTES
# ============================================================

class ClienteDialog(QDialog):
    def __init__(self, parent=None, cliente=None):
        super().__init__(parent)
        self.setWindowTitle("Cliente")
        self.setMinimumWidth(360)
        formulario = QFormLayout(self)

        self.campo_nome = QLineEdit(cliente["nome"] if cliente else "")
        self.campo_telefone = QLineEdit(cliente["telefone"] or "" if cliente else "")
        formulario.addRow("Nome:", self.campo_nome)
        formulario.addRow("Telefone (opcional):", self.campo_telefone)

        botoes = QHBoxLayout()
        salvar = QPushButton("Salvar")
        salvar.clicked.connect(self.accept)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        botoes.addWidget(salvar)
        botoes.addWidget(cancelar)
        formulario.addRow(botoes)


class ClientesTab(QWidget):
    COLUNAS = ["ID", "Nome", "Telefone"]

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        botoes = QHBoxLayout()
        botao_novo = QPushButton("Novo Cliente")
        botao_novo.clicked.connect(self.novo)
        botoes.addWidget(botao_novo)

        botao_editar = QPushButton("Editar")
        botao_editar.clicked.connect(self.editar)
        botoes.addWidget(botao_editar)

        botao_excluir = QPushButton("Excluir")
        botao_excluir.clicked.connect(self.excluir)
        botoes.addWidget(botao_excluir)

        botao_atualizar = QPushButton("Atualizar Lista")
        botao_atualizar.clicked.connect(self.carregar)
        botoes.addWidget(botao_atualizar)
        layout.addLayout(botoes)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self.carregar()

    def carregar(self):
        linhas = [[c["id"], c["nome"], c["telefone"] or ""] for c in listar_clientes()]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def novo(self):
        janela = ClienteDialog(self)
        if janela.exec():
            try:
                criar_cliente(janela.campo_nome.text(), janela.campo_telefone.text(), usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def editar(self):
        id_cliente = id_linha_selecionada(self.tabela, "Selecione um cliente na lista.")
        if id_cliente is None:
            return
        janela = ClienteDialog(self, cliente=buscar_cliente(id_cliente))
        if janela.exec():
            try:
                atualizar_cliente(id_cliente, janela.campo_nome.text(), janela.campo_telefone.text(), usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def excluir(self):
        id_cliente = id_linha_selecionada(self.tabela, "Selecione um cliente na lista.")
        if id_cliente is None:
            return
        if QMessageBox.question(self, "Confirmar", "Excluir este cliente?") == QMessageBox.Yes:
            try:
                excluir_cliente(id_cliente, usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))


# ============================================================
# ABA: FORNECEDORES
# ============================================================

class FornecedorDialog(QDialog):
    def __init__(self, parent=None, fornecedor=None):
        super().__init__(parent)
        self.setWindowTitle("Fornecedor")
        self.setMinimumWidth(360)
        formulario = QFormLayout(self)

        self.campo_nome = QLineEdit(fornecedor["nome"] if fornecedor else "")
        self.campo_cidade = QLineEdit(fornecedor["cidade"] or "" if fornecedor else "")
        self.campo_contato = QLineEdit(fornecedor["contato"] or "" if fornecedor else "")
        formulario.addRow("Nome:", self.campo_nome)
        formulario.addRow("Cidade:", self.campo_cidade)
        formulario.addRow("Contato:", self.campo_contato)

        botoes = QHBoxLayout()
        salvar = QPushButton("Salvar")
        salvar.clicked.connect(self.accept)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        botoes.addWidget(salvar)
        botoes.addWidget(cancelar)
        formulario.addRow(botoes)


class FornecedoresTab(QWidget):
    COLUNAS = ["ID", "Nome", "Cidade", "Contato"]

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        botoes = QHBoxLayout()
        botao_novo = QPushButton("Novo Fornecedor")
        botao_novo.clicked.connect(self.novo)
        botoes.addWidget(botao_novo)

        botao_editar = QPushButton("Editar")
        botao_editar.clicked.connect(self.editar)
        botoes.addWidget(botao_editar)

        botao_excluir = QPushButton("Excluir")
        botao_excluir.clicked.connect(self.excluir)
        botoes.addWidget(botao_excluir)

        botao_atualizar = QPushButton("Atualizar Lista")
        botao_atualizar.clicked.connect(self.carregar)
        botoes.addWidget(botao_atualizar)
        layout.addLayout(botoes)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self.carregar()

    def carregar(self):
        linhas = [[f["id"], f["nome"], f["cidade"] or "", f["contato"] or ""] for f in listar_fornecedores()]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def novo(self):
        janela = FornecedorDialog(self)
        if janela.exec():
            try:
                criar_fornecedor(
                    janela.campo_nome.text(),
                    janela.campo_cidade.text(),
                    janela.campo_contato.text(),
                    usuario=self.usuario,
                )
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def editar(self):
        id_fornecedor = id_linha_selecionada(self.tabela, "Selecione um fornecedor na lista.")
        if id_fornecedor is None:
            return
        janela = FornecedorDialog(self, fornecedor=buscar_fornecedor(id_fornecedor))
        if janela.exec():
            try:
                atualizar_fornecedor(
                    id_fornecedor,
                    janela.campo_nome.text(),
                    janela.campo_cidade.text(),
                    janela.campo_contato.text(),
                    usuario=self.usuario,
                )
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def excluir(self):
        id_fornecedor = id_linha_selecionada(self.tabela, "Selecione um fornecedor na lista.")
        if id_fornecedor is None:
            return
        if QMessageBox.question(self, "Confirmar", "Excluir este fornecedor?") == QMessageBox.Yes:
            try:
                excluir_fornecedor(id_fornecedor, usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))


# ============================================================
# ABA: CARGOS E EQUIPE (Perfis de Acesso + Cargos + Funcionários)
# ============================================================

class _PerfisSubTab(QWidget):
    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        self.id_perfil_atual = None
        self.caixas_opcao = {}

        layout = QHBoxLayout(self)

        esquerda = QVBoxLayout()
        esquerda.addWidget(QLabel("Perfis Cadastrados:"))
        self.lista_perfis = QListWidget()
        self.lista_perfis.currentItemChanged.connect(self._ao_selecionar_perfil)
        esquerda.addWidget(self.lista_perfis)

        botao_novo = QPushButton("+ Novo Perfil Personalizado")
        botao_novo.clicked.connect(self._preparar_novo)
        esquerda.addWidget(botao_novo)
        layout.addLayout(esquerda, 1)

        direita = QVBoxLayout()
        topo_nome = QHBoxLayout()
        topo_nome.addWidget(QLabel("Nome do Perfil:"))
        self.campo_nome = QLineEdit()
        self.campo_nome.setPlaceholderText("Ex: Atendente / Caixa / Repositor")
        topo_nome.addWidget(self.campo_nome)
        direita.addLayout(topo_nome)

        grupo = QGroupBox("Módulos e Funções Liberados neste Perfil")
        layout_grupo = QVBoxLayout(grupo)
        area_rolagem = QScrollArea()
        area_rolagem.setWidgetResizable(True)
        conteudo_opcoes = QWidget()
        layout_opcoes = QVBoxLayout(conteudo_opcoes)

        for chave, descricao in MODULOS_PERMISSOES:
            caixa = QCheckBox(descricao)
            self.caixas_opcao[chave] = caixa
            layout_opcoes.addWidget(caixa)

        layout_opcoes.addStretch()
        area_rolagem.setWidget(conteudo_opcoes)
        layout_grupo.addWidget(area_rolagem)
        direita.addWidget(grupo)

        botoes = QHBoxLayout()
        botao_salvar = QPushButton("Salvar Perfil")
        botao_salvar.clicked.connect(self.salvar)
        botao_excluir = QPushButton("Excluir Perfil")
        botao_excluir.clicked.connect(self.excluir)
        botoes.addWidget(botao_salvar)
        botoes.addWidget(botao_excluir)
        direita.addLayout(botoes)

        layout.addLayout(direita, 2)
        self.carregar()

    def carregar(self, selecionar_id=None):
        self.lista_perfis.blockSignals(True)
        self.lista_perfis.clear()
        perfis = listar_perfis()
        indice_alvo = 0

        for indice, perfil in enumerate(perfis):
            rotulo = f"{perfil['nome']} (Padrão)" if perfil["pre_definido"] else perfil["nome"]
            item = QListWidgetItem(rotulo)
            item.setData(1000, perfil["id"])
            self.lista_perfis.addItem(item)
            if selecionar_id is not None and perfil["id"] == selecionar_id:
                indice_alvo = indice

        self.lista_perfis.blockSignals(False)
        if self.lista_perfis.count() > 0:
            self.lista_perfis.setCurrentRow(indice_alvo)
        else:
            self._preparar_novo()

    def _ao_selecionar_perfil(self, atual, _anterior):
        if not atual:
            return
        perfil = buscar_perfil(atual.data(1000))
        if not perfil:
            return

        self.id_perfil_atual = perfil["id"]
        self.campo_nome.setText(perfil["nome"])
        permissoes = [item for item in (perfil["permissoes"] or "").split(",") if item]
        for chave, caixa in self.caixas_opcao.items():
            caixa.setChecked(chave in permissoes)

    def _preparar_novo(self):
        self.lista_perfis.clearSelection()
        self.id_perfil_atual = None
        self.campo_nome.clear()
        self.campo_nome.setFocus()
        for caixa in self.caixas_opcao.values():
            caixa.setChecked(False)

    def salvar(self):
        marcadas = [chave for chave, caixa in self.caixas_opcao.items() if caixa.isChecked()]
        try:
            if self.id_perfil_atual is None:
                novo_id = criar_perfil(self.campo_nome.text(), marcadas, usuario=self.usuario)
                QMessageBox.information(self, "Sucesso", "Novo perfil de acesso criado.")
                self.carregar(selecionar_id=novo_id)
            else:
                atualizar_perfil(self.id_perfil_atual, self.campo_nome.text(), marcadas, usuario=self.usuario)
                QMessageBox.information(self, "Sucesso", "Perfil de acesso atualizado.")
                self.carregar(selecionar_id=self.id_perfil_atual)
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))

    def excluir(self):
        if self.id_perfil_atual is None:
            QMessageBox.warning(self, "Aviso", "Selecione um perfil cadastrado para excluir.")
            return
        if QMessageBox.question(self, "Confirmar", "Deseja excluir este perfil de acesso?") == QMessageBox.Yes:
            try:
                excluir_perfil(self.id_perfil_atual, usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))


class _CargoEditDialog(QDialog):
    def __init__(self, parent, cargo):
        super().__init__(parent)
        self.setWindowTitle("Editar Cargo")
        self.setMinimumWidth(380)
        formulario = QFormLayout(self)

        self.campo_nome = QLineEdit(cargo["nome"])
        self.campo_salario = criar_campo_valor(largura_min=180)
        self.campo_salario.setValue(float(cargo["salario_base"]))

        self.combo_perfil = QComboBox()
        preencher_combo(
            self.combo_perfil,
            listar_perfis(),
            "nome",
            incluir_vazio=True,
            texto_vazio="(sem acesso ao sistema)",
        )
        for indice in range(self.combo_perfil.count()):
            item = self.combo_perfil.itemData(indice)
            if item and item["id"] == cargo["perfil_id"]:
                self.combo_perfil.setCurrentIndex(indice)
                break

        formulario.addRow("Cargo:", self.campo_nome)
        formulario.addRow("Salário Base:", self.campo_salario)
        formulario.addRow("Perfil de Acesso:", self.combo_perfil)

        botoes = QHBoxLayout()
        salvar = QPushButton("Salvar")
        salvar.clicked.connect(self.accept)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        botoes.addWidget(salvar)
        botoes.addWidget(cancelar)
        formulario.addRow(botoes)


class _CargosSubTab(QWidget):
    COLUNAS = ["ID", "Cargo", "Perfil de Acesso", "Salário Base", "Qtd. Funcionários", "Custo Total"]

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        formulario = QHBoxLayout()
        formulario.addWidget(QLabel("Cargo:"))
        self.campo_nome = QLineEdit()
        self.campo_nome.setMinimumWidth(150)
        formulario.addWidget(self.campo_nome)

        formulario.addWidget(QLabel("Salário Base:"))
        self.campo_salario = criar_campo_valor(largura_min=150)
        formulario.addWidget(self.campo_salario)

        formulario.addWidget(QLabel("Perfil de Acesso:"))
        self.combo_perfil = QComboBox()
        self.combo_perfil.setMinimumWidth(180)
        formulario.addWidget(self.combo_perfil)

        botao_criar = QPushButton("Novo Cargo")
        botao_criar.clicked.connect(self.criar)
        formulario.addWidget(botao_criar)

        botao_editar = QPushButton("Editar")
        botao_editar.clicked.connect(self.editar)
        formulario.addWidget(botao_editar)

        botao_excluir = QPushButton("Excluir")
        botao_excluir.clicked.connect(self.excluir)
        formulario.addWidget(botao_excluir)
        layout.addLayout(formulario)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self.carregar()

    def showEvent(self, event):
        super().showEvent(event)
        self.carregar()

    def carregar(self):
        preencher_combo(
            self.combo_perfil,
            listar_perfis(),
            "nome",
            incluir_vazio=True,
            texto_vazio="(sem acesso ao sistema)",
        )
        linhas = [
            [
                c["id"],
                c["nome"],
                c["perfil_nome"] or "(sem acesso ao sistema)",
                f"R$ {float(c['salario_base']):.2f}",
                c["qtd_funcionarios"],
                f"R$ {float(c['custo_total']):.2f}",
            ]
            for c in listar_cargos()
        ]
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def criar(self):
        perfil = self.combo_perfil.currentData()
        id_perfil = perfil["id"] if perfil else None
        try:
            criar_cargo(self.campo_nome.text(), self.campo_salario.value(), id_perfil=id_perfil, usuario=self.usuario)
            self.campo_nome.clear()
            self.campo_salario.setValue(0)
            self.carregar()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))

    def editar(self):
        id_cargo = id_linha_selecionada(self.tabela, "Selecione um cargo na lista.")
        if id_cargo is None:
            return
        cargo = consultar_um("SELECT * FROM cargos WHERE id = ?", (id_cargo,))
        if not cargo:
            return
        janela = _CargoEditDialog(self, cargo)
        if janela.exec():
            perfil = janela.combo_perfil.currentData()
            id_perfil = perfil["id"] if perfil else None
            try:
                atualizar_cargo(
                    id_cargo,
                    janela.campo_nome.text(),
                    janela.campo_salario.value(),
                    id_perfil=id_perfil,
                    usuario=self.usuario,
                )
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def excluir(self):
        id_cargo = id_linha_selecionada(self.tabela, "Selecione um cargo na lista.")
        if id_cargo is None:
            return
        if QMessageBox.question(self, "Confirmar", "Excluir este cargo?") == QMessageBox.Yes:
            try:
                excluir_cargo(id_cargo, usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))


class _FuncionarioEditDialog(QDialog):
    def __init__(self, parent, funcionario):
        super().__init__(parent)
        self.setWindowTitle("Editar Funcionário")
        self.setMinimumWidth(380)
        formulario = QFormLayout(self)

        self.campo_nome = QLineEdit(funcionario["nome"])
        self.combo_cargo = QComboBox()
        preencher_combo(self.combo_cargo, listar_cargos(), "nome", incluir_vazio=True)
        for indice in range(self.combo_cargo.count()):
            item = self.combo_cargo.itemData(indice)
            if item and item["id"] == funcionario["cargo_id"]:
                self.combo_cargo.setCurrentIndex(indice)
                break

        self.campo_login = QLineEdit(funcionario["login"] or "")
        if funcionario["login"] == "admin":
            self.campo_login.setEnabled(False)

        self.campo_senha = QLineEdit()
        self.campo_senha.setEchoMode(QLineEdit.Password)
        self.campo_senha.setPlaceholderText("Deixe em branco para manter a senha atual")

        self.caixa_proprietario = QCheckBox("Acesso Total (Proprietário/Admin)")
        self.caixa_proprietario.setChecked(funcionario["eh_proprietario"] == 1)
        if funcionario["login"] == "admin":
            self.caixa_proprietario.setEnabled(False)

        formulario.addRow("Nome:", self.campo_nome)
        formulario.addRow("Cargo:", self.combo_cargo)
        formulario.addRow("Login:", self.campo_login)
        formulario.addRow("Nova Senha:", self.campo_senha)
        formulario.addRow("", self.caixa_proprietario)

        botoes = QHBoxLayout()
        salvar = QPushButton("Salvar")
        salvar.clicked.connect(self.accept)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        botoes.addWidget(salvar)
        botoes.addWidget(cancelar)
        formulario.addRow(botoes)


class _FuncionariosSubTab(QWidget):
    COLUNAS = ["ID", "Nome", "Cargo", "Perfil Herdado", "Login", "Proprietário"]

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        layout = QVBoxLayout(self)

        formulario = QHBoxLayout()
        formulario.addWidget(QLabel("Nome:"))
        self.campo_nome = QLineEdit()
        self.campo_nome.setMinimumWidth(140)
        formulario.addWidget(self.campo_nome)

        formulario.addWidget(QLabel("Cargo:"))
        self.combo_cargo = QComboBox()
        self.combo_cargo.setMinimumWidth(150)
        formulario.addWidget(self.combo_cargo)

        formulario.addWidget(QLabel("Login:"))
        self.campo_login = QLineEdit()
        self.campo_login.setPlaceholderText("Opcional")
        self.campo_login.setMinimumWidth(110)
        formulario.addWidget(self.campo_login)

        formulario.addWidget(QLabel("Senha:"))
        self.campo_senha = QLineEdit()
        self.campo_senha.setEchoMode(QLineEdit.Password)
        self.campo_senha.setPlaceholderText("Senha de acesso")
        self.campo_senha.setMinimumWidth(110)
        formulario.addWidget(self.campo_senha)

        self.caixa_proprietario = QCheckBox("Proprietário")
        formulario.addWidget(self.caixa_proprietario)

        botao_criar = QPushButton("Cadastrar")
        botao_criar.clicked.connect(self.criar)
        formulario.addWidget(botao_criar)

        botao_editar = QPushButton("Editar")
        botao_editar.clicked.connect(self.editar)
        formulario.addWidget(botao_editar)

        botao_excluir = QPushButton("Excluir")
        botao_excluir.clicked.connect(self.excluir)
        formulario.addWidget(botao_excluir)
        layout.addLayout(formulario)

        self.tabela = criar_tabela(self.COLUNAS)
        layout.addWidget(self.tabela)
        self.carregar()

    def showEvent(self, event):
        super().showEvent(event)
        self.carregar()

    def carregar(self):
        preencher_combo(self.combo_cargo, listar_cargos(), "nome", incluir_vazio=True)
        linhas = []
        for f in listar_funcionarios():
            perfil_texto = "Administrador (Total)" if f["eh_proprietario"] else (f["perfil_nome"] or "(sem acesso)")
            linhas.append([
                f["id"],
                f["nome"],
                f["cargo_nome"] or "-",
                perfil_texto,
                f["login"] or "(sem login)",
                "Sim" if f["eh_proprietario"] else "Não",
            ])
        preencher_tabela(self.tabela, self.COLUNAS, linhas)

    def criar(self):
        cargo = self.combo_cargo.currentData()
        id_cargo = cargo["id"] if cargo else None
        try:
            criar_funcionario(
                nome=self.campo_nome.text(),
                id_cargo=id_cargo,
                login=self.campo_login.text(),
                senha=self.campo_senha.text(),
                eh_proprietario=self.caixa_proprietario.isChecked(),
                usuario=self.usuario,
            )
            self.campo_nome.clear()
            self.campo_login.clear()
            self.campo_senha.clear()
            self.caixa_proprietario.setChecked(False)
            self.carregar()
        except ValueError as erro:
            QMessageBox.critical(self, "Erro", str(erro))

    def editar(self):
        id_funcionario = id_linha_selecionada(self.tabela, "Selecione um funcionário na lista.")
        if id_funcionario is None:
            return
        funcionario = consultar_um("SELECT * FROM funcionarios WHERE id = ?", (id_funcionario,))
        if not funcionario:
            return
        janela = _FuncionarioEditDialog(self, funcionario)
        if janela.exec():
            cargo = janela.combo_cargo.currentData()
            id_cargo = cargo["id"] if cargo else None
            try:
                atualizar_funcionario(
                    id_funcionario=id_funcionario,
                    nome=janela.campo_nome.text(),
                    id_cargo=id_cargo,
                    login=janela.campo_login.text(),
                    nova_senha=janela.campo_senha.text(),
                    eh_proprietario=janela.caixa_proprietario.isChecked(),
                    usuario=self.usuario,
                )
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))

    def excluir(self):
        id_funcionario = id_linha_selecionada(self.tabela, "Selecione um funcionário na lista.")
        if id_funcionario is None:
            return
        if QMessageBox.question(self, "Confirmar", "Excluir este funcionário?") == QMessageBox.Yes:
            try:
                excluir_funcionario(id_funcionario, usuario=self.usuario)
                self.carregar()
            except ValueError as erro:
                QMessageBox.critical(self, "Erro", str(erro))


class EquipeTab(QWidget):
    def __init__(self, usuario):
        super().__init__()
        layout = QVBoxLayout(self)
        sub_abas = QTabWidget()
        sub_abas.addTab(_PerfisSubTab(usuario), "Perfis de Acesso")
        sub_abas.addTab(_CargosSubTab(usuario), "Cargos e Custos")
        sub_abas.addTab(_FuncionariosSubTab(usuario), "Funcionários")
        layout.addWidget(sub_abas)

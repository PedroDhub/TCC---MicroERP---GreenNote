from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QTabWidget, QVBoxLayout, QWidget
from src.db import buscar_empresa
from src.ui.cadastros_tabs import ClientesTab, EquipeTab, FornecedoresTab, ProdutosTab
from src.ui.gestao_tabs import FinanceiroTab, HistoricoTab, RelatoriosTab
from src.ui.operacoes_tabs import EstoqueTab, ServicosTab, VendasTab


class MainWindow(QMainWindow):
    logout_solicitado = Signal()

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        self._fazendo_logout = False

        empresa = buscar_empresa()
        nome_empresa = empresa["nome"] if empresa else "GreenNote"

        eh_admin = usuario["eh_proprietario"] == 1
        nome_perfil = "Administrador" if eh_admin else (usuario["perfil_nome"] or "Sem perfil")

        permissoes = []
        if usuario["permissoes"]:
            permissoes = [item for item in usuario["permissoes"].split(",") if item]

        self.setWindowTitle(f"{nome_empresa} | MicroERP GreenNote — {usuario['nome']} ({nome_perfil})")
        self.resize(1180, 740)

        container = QWidget()
        layout_principal = QVBoxLayout(container)
        layout_principal.setContentsMargins(8, 8, 8, 8)

        # Barra superior com identificação e botão de Logout
        barra_topo = QHBoxLayout()
        lbl_info = QLabel(f"<b>{nome_empresa}</b>  |  Usuário: {usuario['nome']} ({nome_perfil})")
        barra_topo.addWidget(lbl_info)
        barra_topo.addStretch()

        btn_logout = QPushButton("Logout (Trocar Usuário)")
        btn_logout.clicked.connect(self.fazer_logout)
        barra_topo.addWidget(btn_logout)
        layout_principal.addLayout(barra_topo)

        abas = QTabWidget()

        if eh_admin or "vendas" in permissoes:
            abas.addTab(VendasTab(usuario), "Vendas")

        if eh_admin or "servicos" in permissoes:
            abas.addTab(ServicosTab(usuario), "Serviços")

        if eh_admin or "estoque_ver" in permissoes or "estoque_mov" in permissoes:
            pode_movimentar = eh_admin or "estoque_mov" in permissoes
            abas.addTab(EstoqueTab(usuario, pode_movimentar), "Estoque")

        if eh_admin or "produtos_ver" in permissoes or "produtos_ger" in permissoes:
            pode_editar_produtos = eh_admin or "produtos_ger" in permissoes
            abas.addTab(ProdutosTab(usuario, pode_editar_produtos), "Produtos")

        if eh_admin or "clientes" in permissoes:
            abas.addTab(ClientesTab(usuario), "Clientes")

        if eh_admin or "fornecedores" in permissoes:
            abas.addTab(FornecedoresTab(usuario), "Fornecedores")

        if eh_admin or "financeiro_receber" in permissoes or "financeiro_pagar" in permissoes:
            pode_receber = eh_admin or "financeiro_receber" in permissoes
            pode_pagar = eh_admin or "financeiro_pagar" in permissoes
            abas.addTab(FinanceiroTab(usuario, pode_receber, pode_pagar), "Financeiro")

        if eh_admin or "relatorios" in permissoes:
            abas.addTab(RelatoriosTab(), "Relatórios")

        if eh_admin:
            abas.addTab(EquipeTab(usuario), "Cargos e Equipe")
            abas.addTab(HistoricoTab(), "Histórico")

        layout_principal.addWidget(abas)
        self.setCentralWidget(container)

    def fazer_logout(self):
        confirmacao = QMessageBox.question(
            self,
            "Confirmar Logout",
            "Deseja sair da sessão atual e voltar para a tela inicial?",
        )
        if confirmacao == QMessageBox.Yes:
            self._fazendo_logout = True
            self.logout_solicitado.emit()
            self.close()
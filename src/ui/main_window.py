from PySide6.QtWidgets import QMainWindow, QTabWidget
from src.ui.cadastros_tabs import ClientesTab, EquipeTab, FornecedoresTab, ProdutosTab
from src.ui.gestao_tabs import FinanceiroTab, HistoricoTab, RelatoriosTab
from src.ui.operacoes_tabs import EstoqueTab, ServicosTab, VendasTab


class MainWindow(QMainWindow):
    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario

        eh_admin = usuario["eh_proprietario"] == 1
        nome_perfil = "Administrador" if eh_admin else (usuario["perfil_nome"] or "Sem perfil")

        permissoes = []
        if usuario["permissoes"]:
            permissoes = [item for item in usuario["permissoes"].split(",") if item]

        self.setWindowTitle(f"MicroERP GreenNote — {usuario['nome']} ({nome_perfil})")
        self.resize(1180, 740)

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

        self.setCentralWidget(abas)

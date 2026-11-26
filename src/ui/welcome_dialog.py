from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from src.db import buscar_empresa, cadastrar_empresa_inicial
from src.ui.login_dialog import LoginDialog


class CriarEmpresaDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuração Inicial — Criar Empresa")
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        grupo_empresa = QGroupBox("Dados da Empresa")
        form_empresa = QFormLayout(grupo_empresa)
        self.campo_nome_empresa = QLineEdit()
        self.campo_nome_empresa.setPlaceholderText("Ex: GreenNote Comércio e Serviços")
        self.campo_cnpj = QLineEdit()
        self.campo_cnpj.setPlaceholderText("Opcional")
        self.campo_telefone = QLineEdit()
        self.campo_telefone.setPlaceholderText("Opcional")
        self.campo_cidade = QLineEdit()
        self.campo_cidade.setPlaceholderText("Opcional")

        form_empresa.addRow("Nome da Empresa*:", self.campo_nome_empresa)
        form_empresa.addRow("CNPJ:", self.campo_cnpj)
        form_empresa.addRow("Telefone:", self.campo_telefone)
        form_empresa.addRow("Cidade:", self.campo_cidade)
        layout.addWidget(grupo_empresa)

        grupo_admin = QGroupBox("Administrador / Proprietário")
        form_admin = QFormLayout(grupo_admin)
        self.campo_nome_admin = QLineEdit()
        self.campo_nome_admin.setPlaceholderText("Seu nome completo")
        self.campo_login_admin = QLineEdit()
        self.campo_login_admin.setPlaceholderText("Ex: admin")
        self.campo_senha_admin = QLineEdit()
        self.campo_senha_admin.setEchoMode(QLineEdit.Password)
        self.campo_senha_admin.setPlaceholderText("Crie uma senha de acesso")

        form_admin.addRow("Nome*:", self.campo_nome_admin)
        form_admin.addRow("Login*:", self.campo_login_admin)
        form_admin.addRow("Senha*:", self.campo_senha_admin)
        layout.addWidget(grupo_admin)

        botoes = QHBoxLayout()
        btn_salvar = QPushButton("Criar Empresa e Continuar")
        btn_salvar.clicked.connect(self.salvar)
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        botoes.addWidget(btn_salvar)
        botoes.addWidget(btn_cancelar)
        layout.addLayout(botoes)

    def salvar(self):
        try:
            cadastrar_empresa_inicial(
                nome_empresa=self.campo_nome_empresa.text(),
                cnpj=self.campo_cnpj.text(),
                telefone=self.campo_telefone.text(),
                cidade=self.campo_cidade.text(),
                nome_admin=self.campo_nome_admin.text(),
                login_admin=self.campo_login_admin.text(),
                senha_admin=self.campo_senha_admin.text(),
            )
            QMessageBox.information(self, "Sucesso", "Empresa e administrador cadastrados com sucesso!")
            self.accept()
        except ValueError as erro:
            QMessageBox.warning(self, "Atenção", str(erro))


class WelcomeDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.usuario_autenticado = None
        self.setWindowTitle("GreenNote — MicroERP")
        self.setFixedSize(460, 320)

        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setAlignment(Qt.AlignCenter)
        self.layout_principal.setSpacing(14)

        self.layout_principal.addStretch()

        self.lbl_titulo = QLabel("GreenNote")
        self.lbl_titulo.setAlignment(Qt.AlignCenter)
        self.lbl_titulo.setStyleSheet("font-size: 32px; font-weight: bold; color: #2e7d32;")
        self.layout_principal.addWidget(self.lbl_titulo)

        self.lbl_subtitulo = QLabel("Sistema de Gestão MicroERP")
        self.lbl_subtitulo.setAlignment(Qt.AlignCenter)
        self.lbl_subtitulo.setStyleSheet("font-size: 13px; color: #555;")
        self.layout_principal.addWidget(self.lbl_subtitulo)

        self.lbl_empresa = QLabel("")
        self.lbl_empresa.setAlignment(Qt.AlignCenter)
        self.lbl_empresa.setStyleSheet("font-size: 14px; font-weight: bold; margin-top: 4px;")
        self.layout_principal.addWidget(self.lbl_empresa)

        self.layout_principal.addSpacing(12)

        self.btn_acao_principal = QPushButton()
        self.btn_acao_principal.setFixedWidth(220)
        self.btn_acao_principal.setFixedHeight(38)
        self.btn_acao_principal.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.btn_acao_principal.clicked.connect(self._executar_acao_principal)

        box_btn_principal = QHBoxLayout()
        box_btn_principal.addStretch()
        box_btn_principal.addWidget(self.btn_acao_principal)
        box_btn_principal.addStretch()
        self.layout_principal.addLayout(box_btn_principal)

        self.btn_fechar = QPushButton("Fechar Programa")
        self.btn_fechar.setFixedWidth(220)
        self.btn_fechar.clicked.connect(self.reject)

        box_btn_fechar = QHBoxLayout()
        box_btn_fechar.addStretch()
        box_btn_fechar.addWidget(self.btn_fechar)
        box_btn_fechar.addStretch()
        self.layout_principal.addLayout(box_btn_fechar)

        self.layout_principal.addStretch()
        self._atualizar_estado()

    def _atualizar_estado(self):
        self.empresa = buscar_empresa()
        if self.empresa:
            self.lbl_empresa.setText(f"Empresa: {self.empresa['nome']}")
            self.btn_acao_principal.setText("Logar")
        else:
            self.lbl_empresa.setText("Nenhuma empresa configurada")
            self.btn_acao_principal.setText("Criar Empresa")

    def _executar_acao_principal(self):
        if not self.empresa:
            dialogo_empresa = CriarEmpresaDialog(self)
            if dialogo_empresa.exec() == QDialog.Accepted:
                self._atualizar_estado()
        else:
            login = LoginDialog()
            if login.exec() == QDialog.Accepted and login.usuario_autenticado is not None:
                self.usuario_autenticado = login.usuario_autenticado
                self.accept()
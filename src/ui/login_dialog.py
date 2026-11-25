from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from src.cadastros import autenticar_usuario


class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.usuario_autenticado = None
        self.setWindowTitle("MicroERP GreenNote - Login")
        self.setFixedSize(380, 220)

        layout = QVBoxLayout(self)

        titulo = QLabel("MicroERP GreenNote")
        titulo.setAlignment(Qt.AlignCenter)
        titulo.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 6px;")
        layout.addWidget(titulo)

        formulario = QFormLayout()
        self.campo_login = QLineEdit()
        self.campo_login.setPlaceholderText("Digite seu usuário")
        self.campo_senha = QLineEdit()
        self.campo_senha.setEchoMode(QLineEdit.Password)
        self.campo_senha.setPlaceholderText("Digite sua senha")
        self.campo_senha.returnPressed.connect(self.entrar)

        formulario.addRow("Usuário:", self.campo_login)
        formulario.addRow("Senha:", self.campo_senha)
        layout.addLayout(formulario)

        botoes = QHBoxLayout()
        botao_entrar = QPushButton("Entrar")
        botao_entrar.clicked.connect(self.entrar)
        botao_sair = QPushButton("Sair")
        botao_sair.clicked.connect(self.reject)
        botoes.addWidget(botao_entrar)
        botoes.addWidget(botao_sair)
        layout.addLayout(botoes)

    def entrar(self):
        try:
            usuario = autenticar_usuario(self.campo_login.text(), self.campo_senha.text())
        except ValueError as erro:
            QMessageBox.warning(self, "Acesso restrito", str(erro))
            return

        if not usuario:
            QMessageBox.warning(self, "Acesso negado", "Usuário ou senha inválidos.")
            self.campo_senha.clear()
            self.campo_senha.setFocus()
            return

        self.usuario_autenticado = usuario
        self.accept()

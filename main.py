import sys
from PySide6.QtWidgets import QApplication
from src.db import inicializar_banco
from src.ui.login_dialog import LoginDialog
from src.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    inicializar_banco()

    login = LoginDialog()
    if login.exec() != LoginDialog.Accepted or login.usuario_autenticado is None:
        sys.exit(0)

    janela = MainWindow(login.usuario_autenticado)
    janela.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

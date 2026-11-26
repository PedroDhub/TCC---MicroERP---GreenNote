import sys
from PySide6.QtWidgets import QApplication
from src.db import inicializar_banco
from src.ui.main_window import MainWindow
from src.ui.welcome_dialog import WelcomeDialog


def main():
    app = QApplication(sys.argv)
    inicializar_banco()

    while True:
        tela_inicial = WelcomeDialog()
        if tela_inicial.exec() != WelcomeDialog.Accepted or tela_inicial.usuario_autenticado is None:
            break

        quer_logout = False

        def ao_pedir_logout():
            nonlocal quer_logout
            quer_logout = True

        janela = MainWindow(tela_inicial.usuario_autenticado)
        janela.logout_solicitado.connect(ao_pedir_logout)
        janela.show()
        app.exec()

        if not quer_logout:
            break

    sys.exit(0)


if __name__ == "__main__":
    main()
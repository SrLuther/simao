import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from .configuracao import carregar, pasta_dados
from .conversa import Conversa
from .ia import ClienteIA
from .memoria import Memoria
from .ui.janela import JanelaPrincipal


class SemNavegador:
    def pesquisar_google(self, termo):
        return "O navegador ainda não está disponível."

    def texto_atual(self):
        return ""

    def captura_png(self):
        return b""


def main():
    app = QApplication(sys.argv)
    config = carregar()
    memoria = Memoria(pasta_dados())
    conversa = Conversa(config, ClienteIA(config), memoria, SemNavegador())
    janela = JanelaPrincipal(conversa, config, memoria)
    janela.show()
    if not (config.chave_nvidia or config.chave_gemini):
        QTimer.singleShot(0, janela.abrir_configuracoes)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from .configuracao import carregar, pasta_dados
from .conversa import Conversa
from .ia import ClienteIA
from .memoria import Memoria
from .ui.janela import JanelaPrincipal
from .ui.navegador import Navegador, PonteNavegador


def main():
    app = QApplication(sys.argv)
    config = carregar()
    memoria = Memoria(pasta_dados())
    janela = JanelaPrincipal(None, config, memoria)
    navegador = Navegador()
    janela.por_navegador(navegador)
    ponte = PonteNavegador(navegador, mostrar=janela.mostrar_navegador)
    janela.conversa = Conversa(config, ClienteIA(config), memoria, ponte)
    janela.show()
    if not (config.chave_nvidia or config.chave_gemini):
        QTimer.singleShot(0, janela.abrir_configuracoes)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

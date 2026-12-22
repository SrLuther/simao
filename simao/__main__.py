import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication

from . import tempo, windows
from .configuracao import carregar, pasta_dados, salvar
from .conversa import Conversa
from .ia import ClienteIA
from .memoria import Memoria
from .ui.janela import JanelaPrincipal
from .ui.navegador import Navegador, PonteNavegador
from .voz.controle import ControleVoz
from .voz.escuta import Escuta
from .voz.fala import VozSaida


def criar_atalho():
    area = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
    windows.criar_atalho(sys.executable, Path(area))


def main():
    app = QApplication(sys.argv)
    config = carregar()
    memoria = Memoria(pasta_dados())
    janela = JanelaPrincipal(None, config, memoria)
    navegador = Navegador()
    janela.por_navegador(navegador)
    ponte = PonteNavegador(navegador, mostrar=janela.mostrar_navegador)
    janela.conversa = Conversa(config, ClienteIA(config), memoria, ponte)
    saida = VozSaida(config.voz)
    controle = ControleVoz(saida, Escuta())
    janela.por_voz(controle)
    windows.registrar_tecla_global(app, controle.apertar_botao)

    instalado = getattr(sys, "frozen", False)  # só o .exe mexe no Windows

    def aplicar_opcoes():
        saida.usar(config.voz)
        controle.escuta.ligar_chamado(config.chamado_ligado)
        if instalado:
            windows.iniciar_com_windows(config.iniciar_com_windows, sys.executable)

    janela.configurou.connect(aplicar_opcoes)

    def atualizar_tempo():
        janela.atualizar_previsao(tempo.previsao)

    janela.configurou.connect(atualizar_tempo)
    relogio_do_tempo = QTimer(janela)
    relogio_do_tempo.timeout.connect(atualizar_tempo)
    relogio_do_tempo.start(60 * 60 * 1000)
    atualizar_tempo()
    aplicar_opcoes()
    if instalado:
        janela.criar_atalho = criar_atalho
        if not config.atalho_criado:
            criar_atalho()
            config.atalho_criado = True
            salvar(config)
    janela.show()
    if not saida.disponivel:
        janela._avisar("Não achei uma voz em português do Brasil no Windows. Vou responder só por escrito.")
    if not (config.chave_nvidia or config.chave_gemini):
        QTimer.singleShot(0, janela.abrir_configuracoes)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

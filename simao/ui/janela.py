"""Janela principal."""
import html
import sys
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton,
                               QSplitter, QTextBrowser, QVBoxLayout, QWidget)

from ..conversa import Fala
from ..ia import PROVEDORES
from .configuracoes import DialogoConfiguracoes

_DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
         "sábado", "domingo"]


def pasta_recursos() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parents[2])) / "assets"


def saudacao_relogio(agora: datetime) -> str:
    return f"{_DIAS[agora.weekday()]}, {agora:%d/%m/%Y · %H:%M}"


class JanelaPrincipal(QMainWindow):
    respondeu = Signal(object)
    abrir_link = Signal(str)
    configurou = Signal()

    def __init__(self, conversa, config, memoria):
        super().__init__()
        self.conversa, self.config, self.memoria = conversa, config, memoria
        self.setWindowTitle("Simão")
        self.setWindowIcon(QIcon(str(pasta_recursos() / "gato.ico")))
        self.resize(1200, 760)

        gato = QLabel()
        gato.setPixmap(QPixmap(str(pasta_recursos() / "gato.png")).scaled(
            96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.relogio = QLabel()
        self.provedor = QLabel()
        self.estado = QLabel()
        informacoes = QVBoxLayout()
        for rotulo in (self.relogio, self.provedor, self.estado):
            informacoes.addWidget(rotulo)
        engrenagem = QPushButton("Configurações")
        engrenagem.clicked.connect(self.abrir_configuracoes)
        self.alternar_navegador = QPushButton("Esconder navegador")
        self.alternar_navegador.hide()
        self.alternar_navegador.clicked.connect(
            lambda: self.mostrar_navegador(self.navegador.isHidden()))
        self.topo = QHBoxLayout()
        self.topo.addWidget(gato)
        self.topo.addLayout(informacoes, 1)
        self.topo.addWidget(self.alternar_navegador, 0, Qt.AlignTop)
        self.topo.addWidget(engrenagem, 0, Qt.AlignTop)

        self.historico = QTextBrowser()
        self.historico.setOpenLinks(False)
        self.historico.anchorClicked.connect(lambda url: self.abrir_link.emit(url.toString()))

        self.campo = QLineEdit()
        self.campo.setPlaceholderText("Escreva para o Simão...")
        self.campo.returnPressed.connect(self._enviar_campo)
        self.botao_enviar = QPushButton("Enviar")
        self.botao_enviar.clicked.connect(self._enviar_campo)
        self.linha = QHBoxLayout()
        self.linha.addWidget(self.campo, 1)
        self.linha.addWidget(self.botao_enviar)

        esquerda = QWidget()
        coluna = QVBoxLayout(esquerda)
        coluna.addLayout(self.topo)
        coluna.addWidget(self.historico, 1)
        coluna.addLayout(self.linha)

        self.painel_direito = QSplitter()
        self.painel_direito.addWidget(esquerda)
        self.setCentralWidget(self.painel_direito)

        self.navegador = None
        self.respondeu.connect(self._mostrar_fala)
        self.ocupado = False
        timer = QTimer(self)
        timer.timeout.connect(self._tique)
        timer.start(1000)
        self._tique()

    def por_navegador(self, navegador):
        self.navegador = navegador
        self.painel_direito.addWidget(navegador)
        self.painel_direito.setSizes([500, 700])
        self.alternar_navegador.show()
        self.abrir_link.connect(self._abrir_no_navegador)

    def mostrar_navegador(self, visivel: bool = True):
        self.navegador.setVisible(visivel)
        self.alternar_navegador.setText("Esconder navegador" if visivel else "Mostrar navegador")

    def _abrir_no_navegador(self, url: str):
        self.mostrar_navegador()
        self.navegador.abrir(url)

    def _tique(self):
        self.relogio.setText(saudacao_relogio(datetime.now()))

    def _acrescentar(self, quem: str, texto: str, extra: str = ""):
        corpo = html.escape(texto).replace("\n", "<br>")
        self.historico.append(f"<p><b>{html.escape(quem)}:</b> {corpo}{extra}</p>")

    def _enviar_campo(self):
        texto = self.campo.text().strip()
        if texto and not self.ocupado:
            self.campo.clear()
            self.enviar(texto)

    def enviar(self, texto: str):
        if self.ocupado:
            return
        self.ocupado = True
        self.botao_enviar.setEnabled(False)
        self.estado.setText("Pensando...")
        self._acrescentar(self.config.nome_usuario or "Você", texto)
        threading.Thread(target=lambda: self.respondeu.emit(self.conversa.responder(texto)),
                         daemon=True).start()

    def _mostrar_fala(self, fala: Fala):
        links = "".join(
            f'<br>• <a href="{html.escape(QUrl(i.link).toString(QUrl.FullyEncoded), quote=True)}">'
            f"{html.escape(i.titulo)}</a> {i.data}" for i in fala.links)
        self._acrescentar("Simão", fala.texto, links)
        if fala.provedor:
            self.provedor.setText(f"Usando: {PROVEDORES[fala.provedor]['nome']}")
        self.estado.setText("")
        self.botao_enviar.setEnabled(True)
        self.ocupado = False

    def abrir_configuracoes(self):
        if DialogoConfiguracoes(self.config, self.memoria, self).exec():
            self.configurou.emit()

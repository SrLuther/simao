"""Os modos compacto e imersivo. São só outra vista: quem faz as coisas continua sendo a janela."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..visual.pantera import Pantera

_ESTILO = """
QWidget { background: #000000; color: #E6EDF5; font-family: "Segoe UI"; font-size: 13px; }
QWidget#compacto { border: 1px solid #18222D; }
QLabel#estado { font-size: 15px; font-weight: 600; }
QLabel#suave { color: #9299A3; }
QPushButton { background: #080C12; border: 1px solid #18222D; border-radius: 12px; padding: 6px 7px; }
QPushButton:hover, QPushButton:focus { border-color: #00D9EF; }
"""


def _botao(texto, acao, linha, dica="") -> QPushButton:
    botao = QPushButton(texto)
    botao.setAutoDefault(False)
    botao.setToolTip(dica)
    botao.clicked.connect(lambda _=False: acao())
    linha.addWidget(botao)
    return botao


class _Vista(QWidget):
    def __init__(self, janela, flags, tamanho_rosto):
        super().__init__(None, flags)
        self.janela = janela
        self.setStyleSheet(_ESTILO)
        self.pantera = Pantera(janela.visual)
        self.pantera.setMinimumSize(*tamanho_rosto)
        self.estado = QLabel(objectName="estado")
        self.microfone = QLabel(objectName="suave")
        self.recado = QLabel(objectName="suave")
        self.recado.setWordWrap(True)
        self.recado.setTextFormat(Qt.PlainText)
        for rotulo in (self.estado, self.microfone, self.recado):
            rotulo.setAlignment(Qt.AlignCenter)

    def mostrar_estado(self, estado, nivel, texto, cor, microfone, fraco):
        self.pantera.fraco = fraco
        self.pantera.definir(estado, nivel)
        self.estado.setText(texto)
        self.estado.setStyleSheet(f"color: {cor};")
        self.microfone.setText(microfone)


class Compacto(_Vista):
    """Janelinha flutuante; arrasta-se por qualquer lugar fora dos botões."""

    def __init__(self, janela):
        super().__init__(janela, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool, (150, 162))
        self.setObjectName("compacto")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Simão compacto")
        self.setFixedWidth(260)
        self._arraste = None
        coluna = QVBoxLayout(self)
        coluna.addWidget(self.pantera, 0, Qt.AlignHCenter)
        for rotulo in (self.estado, self.microfone, self.recado):
            coluna.addWidget(rotulo)
        linha = QHBoxLayout()
        self.falar = _botao("Falar", janela.falar_agora, linha, "Falar com o Simão")
        self.conversar = _botao("Escrever", janela.ir_para_conversa, linha, "Abrir a conversa")
        self.expandir = _botao("Expandir", janela.expandir, linha)
        coluna.addLayout(linha)

    def posicionar(self):
        p = self.janela.visual
        ponto = QPoint(p.compacto_x, p.compacto_y)
        if p.compacto_x < 0 or QGuiApplication.screenAt(ponto) is None:
            area = QGuiApplication.primaryScreen().availableGeometry()
            ponto = QPoint(area.right() - 250, area.bottom() - 330)
        self.move(ponto)
        self.setWindowOpacity(p.opacidade)

    def guardar(self):
        self.janela.visual.compacto_x, self.janela.visual.compacto_y = self.x(), self.y()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._arraste = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self._arraste is not None:
            self.move(e.globalPosition().toPoint() - self._arraste)

    def mouseReleaseEvent(self, _):
        self._arraste = None

    def closeEvent(self, e):
        e.ignore()
        self.janela.expandir()


class Imersivo(_Vista):
    """Tela cheia, fundo preto. Esc sai."""

    def __init__(self, janela):
        super().__init__(janela, Qt.Window, (320, 344))
        self.setWindowTitle("Simão imersivo")
        coluna = QVBoxLayout(self)
        coluna.addWidget(self.pantera, 1)
        for rotulo in (self.estado, self.microfone, self.recado):
            coluna.addWidget(rotulo)
        linha = QHBoxLayout()
        linha.addStretch(1)
        self.falar = _botao("Falar", janela.falar_agora, linha)
        self.sair = _botao("Sair (Esc)", janela.sair_do_imersivo, linha)
        linha.addStretch(1)
        coluna.addLayout(linha)
        coluna.setContentsMargins(40, 40, 40, 30)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.janela.sair_do_imersivo()
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e):
        e.ignore()
        self.hide()

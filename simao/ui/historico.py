"""A conversa em balões."""
import html
import re

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ..fontes import Item


def quebrar_longas(texto: str) -> str:
    """Permite quebrar endereços e palavras enormes, para o balão caber na tela."""
    return re.sub(r"\S{30}(?=\S)", "\\g<0>\u200b", texto)


class Historico(QScrollArea):
    anchorClicked = Signal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        miolo = QWidget()
        self._coluna = QVBoxLayout(miolo)
        self._coluna.addStretch(1)
        self.setWidget(miolo)
        self._linhas: list[str] = []
        self.cor_link = "#5b4bd6"
        barra = self.verticalScrollBar()
        barra.rangeChanged.connect(lambda _a, fim: QTimer.singleShot(0, lambda: barra.setValue(fim)))

    def toPlainText(self) -> str:
        return "\n".join(self._linhas)

    def acrescentar(self, quem: str, texto: str, links: list[Item] = (), do_usuario=False):
        corpo = html.escape(quebrar_longas(texto)).replace("\n", "<br>")
        for item in links:
            endereco = QUrl(item.link).toString(QUrl.FullyEncoded)
            corpo += (f'<br>• <a style="color:{self.cor_link}" href="{html.escape(endereco)}">'
                      f"{html.escape(quebrar_longas(item.titulo))}</a> {item.data}")
        balao = QLabel(corpo)
        balao.setTextFormat(Qt.RichText)
        balao.setWordWrap(True)
        balao.setObjectName("doUsuario" if do_usuario else "doSimao")
        balao.setTextInteractionFlags(Qt.TextBrowserInteraction)
        balao.linkActivated.connect(lambda u: self.anchorClicked.emit(QUrl(u)))
        balao.setToolTip(quem)
        linha = QHBoxLayout()
        if do_usuario:
            linha.addStretch(1)
        linha.addWidget(balao, 4)
        if not do_usuario:
            linha.addStretch(1)
        self._coluna.addLayout(linha)
        self._linhas.append(" ".join([f"{quem}: {texto}", *(f"{i.titulo} {i.data}" for i in links)]))

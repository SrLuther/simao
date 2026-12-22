"""O gato com o aro animado, que mostra o que o Simão está fazendo."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

CORES_ARO = {"ouvindo": "#2f80ff", "falando": "#22c55e", "pensando": "#facc15",
             "repouso": "#f97316", "botao": "#ef4444", "mudo": "#9ca3af"}
LADO, RAIO_FOTO, RAIO = 190, 66, 72
BARRAS = 56


class Aro(QWidget):
    def __init__(self, foto: QPixmap, parent=None):
        super().__init__(parent)
        self.setFixedSize(LADO, LADO)
        self.foto = foto if foto.isNull() else foto.scaled(
            RAIO_FOTO * 2, RAIO_FOTO * 2, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.situacao, self.nivel, self.fase = "botao", 0.0, 0.0
        relogio = QTimer(self)
        relogio.timeout.connect(self.avancar)
        relogio.start(40)

    def definir(self, situacao: str, nivel: float = 0.0):
        self.nivel = nivel
        if situacao != self.situacao:
            self.situacao, self.fase = situacao, 0.0
        self.update()

    def avancar(self):
        if self.situacao in ("falando", "ouvindo", "pensando"):
            self.fase += 0.18
            self.update()

    def paintEvent(self, _evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        centro = QPointF(LADO / 2, LADO / 2)
        cor = QColor(CORES_ARO[self.situacao])
        if not self.foto.isNull():
            p.drawPixmap(QPointF(centro.x() - self.foto.width() / 2, centro.y() - self.foto.height() / 2), self.foto)

        def caneta(c, largura):
            p.setPen(QPen(c, largura, Qt.SolidLine, Qt.RoundCap))

        caneta(cor, 5)
        if self.situacao == "pensando":  # arco girando
            fraco = QColor(cor)
            fraco.setAlpha(70)
            caneta(fraco, 5)
            p.drawEllipse(centro, RAIO, RAIO)
            caneta(cor, 7)
            area = QRectF(centro.x() - RAIO, centro.y() - RAIO, 2 * RAIO, 2 * RAIO)
            p.drawArc(area, int(-self.fase * 900), 110 * 16)
            return
        p.drawEllipse(centro, RAIO, RAIO)
        if self.situacao == "falando":  # ondas de voz em volta do círculo
            caneta(cor, 3)
            for i in range(BARRAS):
                angulo = 2 * math.pi * i / BARRAS
                onda = abs(math.sin(3 * angulo + self.fase * 2) * math.sin(5 * angulo - self.fase * 1.3))
                direcao = QPointF(math.cos(angulo), math.sin(angulo))
                p.drawLine(centro + direcao * (RAIO + 5), centro + direcao * (RAIO + 7 + 14 * onda))
        elif self.situacao == "ouvindo":  # pulsos que crescem com a sua voz
            forca = min(self.nivel * 12, 1.0)
            for k in range(3):
                passo = (self.fase * 0.35 + k / 3) % 1
                anel = QColor(cor)
                anel.setAlpha(int((1 - passo) * (110 + 145 * forca)))
                caneta(anel, 3)
                raio = RAIO + 3 + passo * (12 + 8 * forca)
                p.drawEllipse(centro, raio, raio)

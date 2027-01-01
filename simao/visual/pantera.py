"""O personagem: a referência do dono como rosto e, em camadas próprias, olhos, pálpebras, circuitos e cruz.

Só os olhos (e, de leve, os circuitos) mudam de cor; o rosto é sempre o mesmo. Coordenadas na imagem original.
"""
import math
import sys
import time
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

from .estados import ESTADOS
from .preferencias import Visual

REFERENCIA = Path(getattr(sys, "_MEIPASS", Path(__file__).parents[2])) / "assets" / "pantera" / "referencia.png"
RECORTE = QRect(650, 264, 372, 400)
EIXO = 836.0  # a simetria da referência
_TRANSICAO_S = 0.35
_PISCADA_A_CADA_S, _PISCADA_S = 6.5, 0.22


@lru_cache(maxsize=1)
def _rosto() -> QPixmap:
    return QPixmap(str(REFERENCIA)).copy(RECORTE)


def _espelhar(caminho: QPainterPath) -> QPainterPath:
    saida = QPainterPath(caminho)
    for i in range(saida.elementCount()):
        e = saida.elementAt(i)
        saida.setElementPositionAt(i, 2 * EIXO - e.x, e.y)
    return saida


def _olho() -> QPainterPath:
    p = QPainterPath(QPointF(746, 414))
    p.quadTo(774, 408, 790, 434)
    p.quadTo(763, 442, 746, 414)
    return p


def _circuito() -> QPainterPath:
    p = QPainterPath()
    for linha in (((685.8, 432.5), (698.3, 455), (714.2, 473.3), (729.2, 478), (747.5, 494.7), (747.5, 515),
                   (750.8, 520)),
                  ((685.8, 446.7), (691.7, 455), (693.3, 465.8), (710, 481.7), (724, 487), (729, 492)),
                  ((733.3, 497.5), (738, 501.7), (738, 519), (740.8, 522.5))):
        p.moveTo(*linha[0])
        for ponto in linha[1:]:
            p.lineTo(*ponto)
    p.addEllipse(QPointF(684.2, 428.7), 4, 4)
    p.addEllipse(QPointF(729.2, 495.5), 4, 4)
    return p


OLHOS = (_olho(), _espelhar(_olho()))
IRIS = (QPointF(768.5, 423), QPointF(2 * EIXO - 768.5, 423))
CIRCUITOS = (_circuito(), _espelhar(_circuito()))


def _misturar(de: QColor, para: QColor, quanto: float) -> QColor:
    return QColor(*(round(a + (b - a) * quanto) for a, b in zip(de.getRgb()[:3], para.getRgb()[:3])))


class Pantera(QWidget):
    def __init__(self, prefs: Visual | None = None, parent=None):
        super().__init__(parent)
        self.prefs = prefs or Visual()
        self.estado, self.nivel = "repouso", 0.0
        self.cor_olhos = self._cor_alvo()
        self.brilho, self.palpebra = 0.0, 0.0
        self.fraco = 1.0  # modo OLED parado há tempo
        self._relogio_s = self._nivel_suave = 0.0
        self.relogio = QTimer(self)
        self.relogio.setTimerType(Qt.PreciseTimer)  # o comum do Windows atrasa o quadro
        self._antes_s = 0.0
        self.relogio.timeout.connect(self._quadro_do_relogio)
        self.setMinimumSize(48, 52)
        self.setAccessibleName("Simão")
        self._assentar()

    # estado

    def _cor_alvo(self) -> QColor:
        return QColor(self.prefs.cores.get(self.estado) or ESTADOS[self.estado].cor)

    @property
    def _animado(self) -> bool:
        return self.prefs.animacoes and self.prefs.perfil != "economico"

    def _assentar(self):
        self.cor_olhos = self._cor_alvo()
        self.brilho, self.palpebra = self._brilho_alvo() * self.prefs.intensidade, 0.0
        self.update()

    def definir(self, estado: str, nivel: float = 0.0):
        mudou = estado != self.estado
        self.estado, self.nivel = estado, max(0.0, nivel)
        self.setAccessibleDescription(ESTADOS[estado].rotulo)
        if mudou and not (self.prefs.animacoes and not self.prefs.movimento_reduzido):
            self._assentar()
        elif mudou:
            self.update()

    def _brilho_alvo(self) -> float:
        a = ESTADOS[self.estado]
        alvo = a.brilho
        if not self._animado or self.prefs.movimento_reduzido:
            return alvo
        if a.audio:
            alvo = min(1.0, alvo + min(self._nivel_suave * 4, 0.45))
        if a.pulso:
            alvo *= 0.82 + 0.18 * math.cos(2 * math.pi * a.pulso * self._relogio_s)
        return alvo

    def _quadro_do_relogio(self):
        antes, self._antes_s = self._antes_s, time.monotonic()
        self.passo(min(0.25, self._antes_s - antes))  # tempo real; um engasgo não vira salto

    def passo(self, dt: float):
        """Um quadro de animação; chamado pelo relógio (e pelos testes)."""
        antes = (self.cor_olhos.rgb(), round(self.brilho, 3), self.palpebra)
        self._relogio_s += dt
        self._nivel_suave += (self.nivel - self._nivel_suave) * min(1.0, dt * 8)
        duracao = _TRANSICAO_S / self.prefs.velocidade
        quanto = 1.0 if self.prefs.movimento_reduzido else min(1.0, dt / duracao * 2)
        self.cor_olhos = _misturar(self.cor_olhos, self._cor_alvo(), quanto)
        alvo = self._brilho_alvo() * self.prefs.intensidade
        self.brilho = alvo if abs(alvo - self.brilho) < 0.01 else self.brilho + (alvo - self.brilho) * quanto
        self.palpebra = 0.0
        if self._animado and not self.prefs.movimento_reduzido:
            fase = self._relogio_s % _PISCADA_A_CADA_S - (_PISCADA_A_CADA_S - _PISCADA_S)
            if fase > 0:
                self.palpebra = math.sin(math.pi * fase / _PISCADA_S)
        if antes != (self.cor_olhos.rgb(), round(self.brilho, 3), self.palpebra):
            self.update()

    def recarregar(self):
        """As preferências mudaram."""
        self._assentar()
        self._ligar_relogio(self.isVisible())

    def _ligar_relogio(self, visivel: bool):
        if visivel and self.prefs.animacoes:
            self._antes_s = time.monotonic()
            self.relogio.start(int(1000 / self.prefs.fps))
        else:
            self.relogio.stop()

    def showEvent(self, evento):
        self._ligar_relogio(True)
        super().showEvent(evento)

    def hideEvent(self, evento):
        self._ligar_relogio(False)  # escondido não gasta nada
        super().hideEvent(evento)

    # desenho

    def _quadro(self) -> tuple[float, float, float]:
        escala = min(self.width() / RECORTE.width(), self.height() / RECORTE.height())
        return (escala, (self.width() - RECORTE.width() * escala) / 2,
                (self.height() - RECORTE.height() * escala) / 2)

    def para_tela(self, x: float, y: float) -> QPointF:
        escala, dx, dy = self._quadro()
        return QPointF(dx + (x - RECORTE.x()) * escala, dy + (y - RECORTE.y()) * escala)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor("#000000"))
        escala, dx, dy = self._quadro()
        p.translate(dx, dy)
        p.scale(escala, escala)
        p.translate(-RECORTE.x(), -RECORTE.y())
        p.drawPixmap(RECORTE.topLeft(), _rosto())
        luz = max(0.0, min(1.0, self.brilho * self.fraco))
        cor = QColor(self.cor_olhos)
        for olho, iris in zip(OLHOS, IRIS):
            p.save()
            p.setClipPath(olho)
            halo = QRadialGradient(iris, 28)
            for posicao, alfa in ((0.0, 255), (0.35, 235), (0.62, 110), (1.0, 0)):
                c = QColor(cor)
                c.setAlpha(int(alfa * luz))
                halo.setColorAt(posicao, c)
            p.fillRect(olho.boundingRect(), halo)
            p.setPen(Qt.NoPen)
            pupila = QColor("#000000")
            pupila.setAlpha(int(200 * luz))
            p.setBrush(pupila)
            p.drawEllipse(iris + QPointF(0, 1), 2.4, 7.5)
            if self.palpebra > 0:
                area = olho.boundingRect()
                p.fillRect(QRectF(area.x(), area.y(), area.width(), area.height() * self.palpebra),
                           QColor("#0b0b0b"))
            p.restore()
            aro = QColor(cor)
            aro.setAlpha(int(120 * luz * (1 - self.palpebra)))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(aro, 1.6))
            p.drawPath(olho)
        traco = QColor(cor)
        traco.setAlpha(int(70 * luz))  # os circuitos não competem com os olhos
        p.setPen(QPen(traco, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for circuito in CIRCUITOS:
            p.drawPath(circuito)
        cruz = QColor("#E6EDF5")
        cruz.setAlpha(int(45 * self.fraco))
        p.setPen(QPen(cruz, 1.2))
        p.drawLine(QPointF(EIXO, 337), QPointF(EIXO, 396))
        p.drawLine(QPointF(819, 354.5), QPointF(853, 354.5))

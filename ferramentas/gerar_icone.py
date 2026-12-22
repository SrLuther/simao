"""Desenha a cabeça do gato preto (arte original) em assets/."""
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen, QPolygonF

PRETO, OLHO, ROSA, CLARO = QColor("#111014"), QColor("#ffd23f"), QColor("#e8849a"), QColor("#d8d8e0")


def desenhar(lado=256) -> QImage:
    img = QImage(lado, lado, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(lado / 256, lado / 256)
    p.setPen(QPen(QColor("#5a566a"), 3))
    p.setBrush(PRETO)
    for pontos in ([(38, 130), (44, 18), (120, 74)], [(218, 130), (212, 18), (136, 74)]):
        p.drawPolygon(QPolygonF([QPointF(*x) for x in pontos]))
    p.drawEllipse(30, 58, 196, 180)
    p.setPen(Qt.NoPen)
    p.setBrush(ROSA)
    for pontos in ([(52, 68), (54, 40), (84, 66)], [(204, 68), (202, 40), (172, 66)]):
        p.drawPolygon(QPolygonF([QPointF(*x) for x in pontos]))
    for x in (70, 144):
        p.setBrush(OLHO)
        p.drawEllipse(x, 116, 42, 46)
        p.setBrush(PRETO)
        p.drawEllipse(x + 16, 120, 10, 38)
        p.setBrush(Qt.white)
        p.drawEllipse(x + 24, 124, 8, 8)
    p.setBrush(ROSA)
    p.drawPolygon(QPolygonF([QPointF(118, 176), QPointF(138, 176), QPointF(128, 188)]))
    p.setPen(QPen(CLARO, 3, Qt.SolidLine, Qt.RoundCap))
    for a, b in (((106, 188), (30, 176)), ((106, 196), (34, 204)), ((150, 188), (226, 176)),
                 ((150, 196), (222, 204)), ((128, 188), (116, 204)), ((128, 188), (140, 204))):
        p.drawLine(QPointF(*a), QPointF(*b))
    p.end()
    return img


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    pasta = Path(__file__).parent.parent / "assets"
    pasta.mkdir(exist_ok=True)
    img = desenhar()
    assert img.save(str(pasta / "gato.png")) and img.save(str(pasta / "gato.ico"))

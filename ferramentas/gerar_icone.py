"""Gera assets/gato.png e gato.ico (recorte redondo) a partir de docs/visual/gato-novo.png."""
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QGuiApplication, QImage, QPainter

RAIZ = Path(__file__).parent.parent


def redondo(origem: QImage, lado=256) -> QImage:
    foto = origem.scaled(lado, lado, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    img = QImage(lado, lado, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(foto))
    p.drawEllipse(0, 0, lado, lado)
    p.end()
    return img


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    img = redondo(QImage(str(RAIZ / "docs" / "visual" / "gato-novo.png")))
    assert img.save(str(RAIZ / "assets" / "gato.png")) and img.save(str(RAIZ / "assets" / "gato.ico"))

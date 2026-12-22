from PySide6.QtGui import QColor, QPixmap

from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.aro import CORES_ARO, Aro
from simao.ui.janela import TEXTOS_ESTADO, JanelaPrincipal
from tests.test_janela import ConversaFalsa


def pintados(aro, cor):
    img = aro.grab().toImage()
    alvo = QColor(cor)
    return sum(1 for x in range(0, img.width(), 2) for y in range(0, img.height(), 2)
               if abs(img.pixelColor(x, y).red() - alvo.red()) < 30
               and abs(img.pixelColor(x, y).green() - alvo.green()) < 30
               and abs(img.pixelColor(x, y).blue() - alvo.blue()) < 30)


def test_cada_situacao_pinta_a_sua_cor(app):
    aro = Aro(QPixmap())
    for situacao, cor in CORES_ARO.items():
        aro.definir(situacao)
        assert pintados(aro, cor) > 20, situacao


def test_ondas_se_mexem_so_quando_ha_o_que_mostrar(app):
    aro = Aro(QPixmap())
    for situacao, mexe in (("falando", True), ("ouvindo", True), ("pensando", True), ("repouso", False),
                           ("mudo", False)):
        aro.definir(situacao, nivel=0.1)
        antes = aro.grab().toImage()
        for _ in range(5):
            aro.avancar()
        assert (aro.grab().toImage() != antes) is mexe, situacao


def test_estado_escrito(app, tmp_path):
    assert set(TEXTOS_ESTADO) == set(CORES_ARO)
    config = Config()
    janela = JanelaPrincipal(ConversaFalsa(), config, Memoria(tmp_path))
    assert janela.situacao_texto.text() == "Aperte Falar"
    janela.ocupado = True
    janela.atualizar_aro()
    assert janela.situacao_texto.text() == "Pensando..." and CORES_ARO["pensando"] in janela.situacao_texto.styleSheet()
    assert janela.aro.situacao == "pensando"

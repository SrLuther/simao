"""Nada cortado em Configurações, também em telas pequenas."""
import pytest
from PySide6.QtWidgets import QCheckBox, QDialogButtonBox, QLabel, QScrollArea

from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.configuracoes import DialogoConfiguracoes
from simao.ui.tema import estilo


@pytest.mark.parametrize("largura,altura", [(520, 560), (520, 900), (460, 500), (900, 700)])
def test_textos_inteiros_e_botoes_a_vista(app, tmp_path, largura, altura):
    d = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=lambda c: None)
    d.setStyleSheet(estilo("claro"))
    d.resize(largura, altura)
    d.show()
    app.processEvents()
    area = d.findChild(QScrollArea)
    for rotulo in d.findChildren(QLabel):
        if rotulo.isVisible() and rotulo.wordWrap():
            assert rotulo.height() >= rotulo.heightForWidth(rotulo.width()), rotulo.text()[:40]
    sobra = area.widget().width() - area.viewport().width()
    if area.widget().minimumSizeHint().width() <= area.viewport().width():
        assert sobra <= 0
    else:  # fonte grande demais para a largura: dá para rolar até o fim, nada fica perdido
        assert area.horizontalScrollBar().maximum() >= sobra > 0
    caixa = d.findChild(QDialogButtonBox)
    assert not area.isAncestorOf(caixa) and caixa.geometry().bottom() <= d.height()
    assert all(area.isAncestorOf(c) for c in d.findChildren(QCheckBox))
    d.close()


def test_nao_abre_maior_que_a_tela(app, tmp_path):
    d = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=lambda c: None)
    tela = app.primaryScreen().availableGeometry()
    assert d.height() <= tela.height() and d.width() <= tela.width()

import threading
import time

import pytest
from PySide6.QtCore import QUrl

from simao.ui.navegador import Navegador, PonteNavegador, url_de


@pytest.mark.parametrize("entrada,esperado", [
    ("g1.globo.com", "https://g1.globo.com"),
    ("https://a.com/x", "https://a.com/x"),
    ("clima hoje", "https://www.google.com/search?q=clima+hoje"),
    ("o que é 3.5", "https://www.google.com/search?q=o+que+%C3%A9+3.5"),
    ("javascript:alert(1)", "https://www.google.com/search?q=javascript%3Aalert%281%29"),
    ("file:///c:/x", "https://www.google.com/search?q=file%3A%2F%2F%2Fc%3A%2Fx"),
])
def test_url_de(entrada, esperado):
    assert url_de(entrada) == esperado


def na_thread(app, funcao, limite=30):
    saida = []
    t = threading.Thread(target=lambda: saida.append(funcao()), daemon=True)
    t.start()
    fim = time.time() + limite
    while t.is_alive() and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    assert saida, "não respondeu"
    return saida[0]


def test_ponte_le_texto_e_captura(app):
    nav = Navegador()
    nav.resize(400, 300)
    nav.show()
    carregou = []
    nav.visao.loadFinished.connect(carregou.append)
    nav.visao.setHtml("<p>gato preto na tela</p>", QUrl("https://exemplo.local/"))
    fim = time.time() + 30
    while not carregou and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    ponte = PonteNavegador(nav)
    assert "gato preto na tela" in na_thread(app, ponte.texto_atual)
    assert na_thread(app, ponte.captura_png).startswith(b"\x89PNG")

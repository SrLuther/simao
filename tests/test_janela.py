import time
from datetime import datetime

from simao.configuracao import Config
from simao.conversa import Fala
from simao.fontes import Item
from simao.memoria import Memoria
from simao.ui.janela import JanelaPrincipal, saudacao_relogio


class ConversaFalsa:
    def responder(self, texto):
        return Fala(f"você disse <{texto}>", [Item("Fonte", "https://ex.com/a", "22/12/2026", "")], "nvidia")


def esperar(app, condicao, limite=5):
    fim = time.time() + limite
    while not condicao() and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    assert condicao()


def test_relogio():
    assert saudacao_relogio(datetime(2026, 12, 22, 14, 5)) == "terça-feira, 22/12/2026 · 14:05"


def test_enviar_mostra_resposta(app, tmp_path):
    janela = JanelaPrincipal(ConversaFalsa(), Config(), Memoria(tmp_path))
    respostas = []
    janela.respondeu.connect(respostas.append)
    janela.enviar("oi")
    esperar(app, lambda: respostas)
    historico = janela.historico.toPlainText()
    assert "oi" in historico and "você disse <oi>" in historico and "22/12/2026" in historico
    assert "Nvidia" in janela.provedor.text()


def test_link_clicado_e_repassado(app, tmp_path):
    janela = JanelaPrincipal(ConversaFalsa(), Config(), Memoria(tmp_path))
    abertos = []
    janela.abrir_link.connect(abertos.append)
    from PySide6.QtCore import QUrl

    janela.historico.anchorClicked.emit(QUrl("https://ex.com/a"))
    assert abertos == ["https://ex.com/a"]

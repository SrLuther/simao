"""Navegador integrado e a ponte usada pela conversa (que roda em outra thread)."""
import queue
import re
import time
from urllib.parse import quote_plus

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .. import cancelamento
from ..fontes import ErroFonte

GOOGLE = "https://www.google.com/search?q="
_DOMINIO = re.compile(r"^(localhost|[\w-]+(\.[\w-]+)*\.[a-z]{2,})(:\d+)?(/\S*)?$", re.IGNORECASE)
LIMITE_TEXTO = 12000


def url_de(entrada: str) -> str:
    """Endereço, se parecer um; senão, pesquisa no Google."""
    entrada = entrada.strip()
    if re.match(r"^https?://\S+$", entrada, re.IGNORECASE):
        return entrada
    if _DOMINIO.match(entrada):
        return "https://" + entrada
    return GOOGLE + quote_plus(entrada)


class _Visao(QWebEngineView):
    def createWindow(self, tipo):
        return self  # links de "nova janela" abrem aqui mesmo


class Navegador(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.perfil = QWebEngineProfile("Simao", self)
        self.visao = _Visao()
        self.visao.setPage(QWebEnginePage(self.perfil, self.visao))
        self.endereco = QLineEdit()
        self.endereco.setPlaceholderText("Pesquise no Google ou digite um endereço")
        self.endereco.returnPressed.connect(lambda: self.abrir(url_de(self.endereco.text())))
        self.visao.urlChanged.connect(lambda u: self.endereco.setText(u.toString()))

        barra = QHBoxLayout()
        for rotulo, dica, acao in (("←", "Voltar", self.visao.back), ("→", "Avançar", self.visao.forward),
                                   ("⟳", "Recarregar", self.visao.reload)):
            botao = QPushButton(rotulo)
            botao.setToolTip(dica)
            botao.setFixedWidth(36)
            botao.clicked.connect(acao)
            barra.addWidget(botao)
        barra.addWidget(self.endereco, 1)

        coluna = QVBoxLayout(self)
        coluna.addLayout(barra)
        coluna.addWidget(self.visao, 1)
        self.visao.setUrl(QUrl("https://www.google.com/?hl=pt-BR"))

    def abrir(self, url: str):
        if url.lower().startswith(("http://", "https://")):
            self.visao.setUrl(QUrl(url))


class PonteNavegador(QObject):
    """Implementa conversa.Pagina. Chamar somente fora da thread principal."""
    _pedir = Signal(object)

    def __init__(self, navegador: Navegador, mostrar=lambda: None):
        super().__init__()
        self.navegador, self.mostrar = navegador, mostrar
        self._pedir.connect(lambda tarefa: tarefa(), Qt.QueuedConnection)

    def _na_principal(self, tarefa, limite=20):
        resposta = queue.Queue()
        self._pedir.emit(lambda: tarefa(resposta.put))
        fim = time.monotonic() + limite
        while time.monotonic() < fim:
            try:
                return resposta.get(timeout=0.2)
            except queue.Empty:
                if cancelamento.cancelada():
                    self._pedir.emit(self.navegador.visao.stop)  # para de carregar
                    raise cancelamento.Cancelada from None
        raise ErroFonte("A página demorou demais para responder.")

    def _ler(self, entregar):
        self.navegador.visao.page().toPlainText(lambda t: entregar(t[:LIMITE_TEXTO]))

    def texto_atual(self) -> str:
        return self._na_principal(self._ler)

    def pesquisar_google(self, termo: str) -> str:
        def tarefa(entregar):
            self.mostrar()
            visao = self.navegador.visao

            def pronto(_ok):
                visao.loadFinished.disconnect(pronto)
                if "/sorry/" in visao.url().path():
                    entregar(None)
                else:
                    QTimer.singleShot(1000, lambda: self._ler(entregar))

            visao.loadFinished.connect(pronto)
            self.navegador.abrir(GOOGLE + quote_plus(termo))

        texto = self._na_principal(tarefa)
        if texto is None:
            raise ErroFonte("O Google pediu uma verificação. Resolva na tela do navegador e peça de novo.")
        return texto

    def captura_png(self) -> bytes:
        def tarefa(entregar):
            self.mostrar()  # escondido atrás da agenda, a imagem sairia vazia
            dados = QByteArray()
            buffer = QBuffer(dados)
            buffer.open(QIODevice.WriteOnly)
            imagem = self.navegador.visao.grab()
            if imagem.width() > 1280:
                imagem = imagem.scaledToWidth(1280, Qt.SmoothTransformation)
            imagem.save(buffer, "PNG")
            entregar(bytes(dados.data()))

        return self._na_principal(tarefa)

"""A conversa em balões."""
import html
import re

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QGuiApplication, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..fontes import Item


def quebrar_longas(texto: str) -> str:
    """Permite quebrar endereços e palavras enormes, para o balão caber na tela."""
    return re.sub(r"\S{30}(?=\S)", "\\g<0>\u200b", texto)


_CERCA = re.compile(r"([ \t]*)(`{3,})([^`]*)")
_TITULO = re.compile(r"(#{1,3})\s+(.*)")
_ITEM = re.compile(r"(\s*)([-*+]|\d{1,3}[.)])\s+(.*)")
_MONO = "font-family:Consolas,'Courier New',monospace"
_FUNDO = "background-color:rgba(128,140,160,45)"  # translúcido: serve no claro e no escuro


def _escapar(texto: str) -> str:
    return html.escape(quebrar_longas(texto))


def _na_linha(texto: str) -> str:
    """**negrito** e `código`; o resto é só texto."""
    codigos: list[str] = []

    def guardar(achado):
        codigos.append(f'<span style="{_MONO}; {_FUNDO}">{_escapar(achado[1])}</span>')
        return chr(0xE000 + len(codigos) - 1)  # um caractere só, que a quebra não parte

    texto = re.sub(r"`([^`\n]+)`", guardar, re.sub(r"[\ue000-\uf8ff]", "", texto))
    partes = re.split(r"\*\*(?=[^\s*])(.+?)(?<=[^\s*])\*\*", texto)
    pronto = "".join(f"<b>{_escapar(p)}</b>" if i % 2 else _escapar(p) for i, p in enumerate(partes))
    return re.sub(r"[\ue000-\uf8ff]", lambda m: codigos[ord(m[0]) - 0xE000], pronto)


def _linha(texto: str) -> str:
    if titulo := _TITULO.match(texto):
        tamanho = ("x-large", "large", "medium")[len(titulo[1]) - 1]
        return f'<span style="font-size:{tamanho}"><b>{_na_linha(titulo[2])}</b></span>'
    if item := _ITEM.match(texto):
        marca = item[2] if item[2][0].isdigit() else "•"
        return f"{'&nbsp;' * 2 * len(item[1].expandtabs(4))}{marca} {_na_linha(item[3])}"
    return _na_linha(texto)


def formatar(texto: str, cor_link: str) -> tuple[str, dict[str, str]]:
    """Markdown simples em HTML; devolve também o código de cada link "Copiar código"."""
    partes: list[str] = []
    soltas: list[str] = []
    codigos: dict[str, str] = {}
    linhas = iter(texto.replace("\r\n", "\n").split("\n"))
    for linha in linhas:
        abre = _CERCA.fullmatch(linha)
        if not abre:
            soltas.append(_linha(linha))
            continue
        recuo, cerca, linguagem = abre.groups()
        codigo = []
        for dentro in linhas:  # sem fechamento (resposta cortada), vai até o fim
            if dentro.strip().startswith(cerca) and not dentro.strip().strip("`"):
                break
            codigo.append(dentro[min(len(recuo), len(dentro) - len(dentro.lstrip(" \t"))):])
        chave = f"copiar:{len(codigos)}"
        codigos[chave] = "\n".join(codigo)
        partes.append("<br>".join(soltas))
        soltas = []
        rotulo = f"{_escapar(linguagem.strip())} &nbsp;" if linguagem.strip() else ""
        partes.append(
            f'<table width="100%" cellspacing="0" cellpadding="8" style="{_FUNDO}"><tr><td>'
            f'{rotulo}<a style="color:{cor_link}" href="{chave}">Copiar código</a>'
            f'<pre style="white-space:pre-wrap; {_MONO}">{_escapar(codigos[chave].expandtabs(4))}</pre>'
            "</td></tr></table>")
    partes.append("<br>".join(soltas))
    return "".join(partes), codigos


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
        if do_usuario:
            corpo, codigos = _escapar(texto).replace("\n", "<br>"), {}
        else:
            corpo, codigos = formatar(texto, self.cor_link)
        for item in links:
            endereco = QUrl(item.link).toString(QUrl.FullyEncoded)
            corpo += (f'<br>• <a style="color:{self.cor_link}" href="{html.escape(endereco)}">'
                      f"{html.escape(quebrar_longas(item.titulo))}</a> {item.data}")
        balao = QLabel(corpo)
        balao.setTextFormat(Qt.RichText)
        balao.setWordWrap(True)
        balao.setObjectName("doUsuario" if do_usuario else "doSimao")
        balao.setTextInteractionFlags(Qt.TextBrowserInteraction)
        balao.linkActivated.connect(lambda u: self._abrir(u, codigos))
        balao.setToolTip(quem)
        linha = QHBoxLayout()
        if do_usuario:
            linha.addStretch(1)
        linha.addWidget(balao, 4)
        if not do_usuario:
            linha.addStretch(1)
        self._coluna.addLayout(linha)
        self._linhas.append(" ".join([f"{quem}: {texto}", *(f"{i.titulo} {i.data}" for i in links)]))

    def acrescentar_imagem(self, quem: str, dados: bytes):
        """A imagem gerada; só vai para o disco se o dono mandar salvar."""
        figura = QPixmap()
        figura.loadFromData(dados)
        quadro = QLabel("Não consegui mostrar a imagem." if figura.isNull() else "")
        if not figura.isNull():
            quadro.setPixmap(figura.scaledToWidth(420, Qt.SmoothTransformation))
        quadro.setToolTip(quem)
        salvar = QPushButton("Salvar imagem")
        salvar.clicked.connect(lambda _=False: self._salvar_imagem(dados))
        for widget in (quadro, salvar):
            linha = QHBoxLayout()
            linha.addWidget(widget)
            linha.addStretch(1)
            self._coluna.addLayout(linha)
        self._linhas.append(f"{quem}: [imagem]")

    def _salvar_imagem(self, dados: bytes):
        caminho, _ = QFileDialog.getSaveFileName(self, "Salvar imagem", "simao.jpg", "Imagem (*.jpg)")
        if caminho:
            try:
                with open(caminho, "wb") as arquivo:
                    arquivo.write(dados)
            except OSError:
                self.acrescentar("Simão", "Não consegui salvar a imagem nesse lugar.")

    def _abrir(self, endereco: str, codigos: dict[str, str]):
        if endereco in codigos:
            QGuiApplication.clipboard().setText(codigos[endereco])
        else:
            self.anchorClicked.emit(QUrl(endereco))

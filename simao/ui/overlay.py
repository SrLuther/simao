"""O overlay para jogos (etapas 2B.3 e 2B.4): seleção de região, leitura, tradução e resposta por voz.

Só usa janelas e captura comuns do Windows: nada é injetado no jogo, nada é lido da memória dele
e nada é enviado a ele. A imagem fica só na memória e nunca sai do computador. O texto lido e a
resposta ditada vão aos provedores só para traduzir, nunca à conversa nem à memória do Simão.
"""
import logging
import threading
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSizeGrip,
    QVBoxLayout,
    QWidget,
)

from .. import ocr, registro
from ..atalhos import Ajustes
from ..tradutor import IDIOMAS, ErroTraducao
from ..visual.pantera import Pantera
from ..visual.preferencias import Visual

log = logging.getLogger("simao.overlay")

OBSIDIANA, GRAFITE, CIANO, PLATINA = "#080C12", "#18222D", "#00D9EF", "#E6EDF5"
_ESTILO = f"""
QFrame#painel {{ background: {OBSIDIANA}; border: 1px solid {CIANO}; border-radius: 10px; }}
QLabel {{ color: {PLATINA}; }}
QLabel#estado {{ color: {CIANO}; font-weight: bold; }}
QPushButton {{ background: {GRAFITE}; color: {PLATINA}; border: 1px solid {GRAFITE};
               border-radius: 6px; padding: 4px 9px; }}
QPushButton:hover {{ border-color: {CIANO}; }}
QPlainTextEdit, QComboBox {{ background: {GRAFITE}; color: {PLATINA}; border: none; border-radius: 6px; }}
"""
MINIMO = 8  # pixels: menos que isso é um clique, não uma região


def capturar_regiao(area: QRect) -> QImage:
    """Só o retângulo pedido, no monitor em que ele está."""
    tela = QGuiApplication.screenAt(area.center()) or QGuiApplication.primaryScreen()
    origem = tela.geometry().topLeft()
    return tela.grabWindow(0, area.x() - origem.x(), area.y() - origem.y(),
                           area.width(), area.height()).toImage()


def _toda_preta(imagem: QImage) -> bool:
    passos = 12
    return all(imagem.pixelColor(x * (imagem.width() - 1) // passos, y * (imagem.height() - 1) // passos)
               .rgb() == 0xFF000000 for x in range(passos + 1) for y in range(passos + 1))


def _png(imagem: QImage) -> bytes:
    if max(imagem.width(), imagem.height()) <= 2000:  # letra pequena de jogo é lida melhor ampliada
        imagem = imagem.scaled(imagem.size() * 2, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    dados = QByteArray()
    buffer = QBuffer(dados)
    buffer.open(QIODevice.WriteOnly)
    imagem.save(buffer, "PNG")
    return bytes(dados)


class Seletor(QWidget):
    """Escurece um monitor e deixa o dono arrastar um retângulo. Não fotografa a tela para isso."""

    def __init__(self, tela, escolheu, desistiu):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.tela, self.escolheu, self.desistiu = tela, escolheu, desistiu
        self._inicio = self._fim = None
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self.setGeometry(tela.geometry())

    def iniciar_em(self, ponto: QPoint):
        self._inicio = self._fim = ponto

    def _area(self) -> QRect:
        dx, dy = self._fim.x() - self._inicio.x(), self._fim.y() - self._inicio.y()
        canto = QPoint(min(self._inicio.x(), self._fim.x()), min(self._inicio.y(), self._fim.y()))
        return QRect(canto, QSize(abs(dx), abs(dy)))

    def terminar_em(self, ponto: QPoint):
        if self._inicio is None:
            return
        self._fim = ponto
        self.escolheu(self._area().translated(self.tela.geometry().topLeft()))

    def desistir(self):
        self.desistiu()

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.iniciar_em(evento.position().toPoint())
        else:
            self.desistir()

    def mouseMoveEvent(self, evento):
        if self._inicio is not None:
            self._fim = evento.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.terminar_em(evento.position().toPoint())

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.desistir()

    def paintEvent(self, _):
        tinta = QPainter(self)
        tinta.fillRect(self.rect(), QColor(8, 12, 18, 90))
        tinta.setPen(QColor(PLATINA))
        tinta.drawText(self.rect().adjusted(0, 24, 0, 0), Qt.AlignHCenter | Qt.AlignTop,
                       "Arraste sobre o texto. Esc cancela.")
        if self._inicio is not None:
            tinta.setPen(QPen(QColor(CIANO), 2))
            tinta.drawRect(self._area())


class _Estado(QLabel):
    """O texto do estado também comanda os olhos, para os dois nunca discordarem."""
    _OLHOS = {"Ouvindo": "ouvindo", "Transcrevendo": "processando", "Reconhecendo texto": "processando",
              "Traduzindo": "processando", "Concluído": "concluido", "Falha": "falha"}

    def __init__(self, pantera):
        super().__init__(objectName="estado")
        self.pantera = pantera
        self.setText("Aguardando")

    def setText(self, texto):
        super().setText(texto)
        self.pantera.definir(self._OLHOS.get(texto, "repouso"))


class Overlay(QWidget):
    """A janelinha. Arrasta-se pelo alto e redimensiona-se pelo canto."""

    def __init__(self, controlador):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.controlador = controlador
        self._arraste = None
        self.setWindowTitle("Simão overlay")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)  # aparecer não tira o foco do jogo
        self.setStyleSheet(_ESTILO)
        painel = QFrame(objectName="painel")
        fora = QVBoxLayout(self)
        fora.setContentsMargins(0, 0, 0, 0)
        fora.addWidget(painel)
        coluna = QVBoxLayout(painel)

        self.botoes = {}
        topo = QHBoxLayout()
        self.pantera = Pantera(Visual(animacoes=False))  # durante a partida, sem relógio nem animação
        self.pantera.setFixedSize(48, 52)
        self.estado = _Estado(self.pantera)
        topo.addWidget(self.pantera)
        topo.addWidget(self.estado, 1)
        for chave, texto, acao in (("selecionar", "Selecionar", controlador.selecionar),
                                   ("compacto", "Compacto", controlador.alternar_compacto),
                                   ("ocultar", "✕", controlador.esconder)):
            topo.addWidget(self._botao(chave, texto, acao))
        coluna.addLayout(topo)

        self.aviso = QLabel()
        self.aviso.setTextFormat(Qt.PlainText)
        self.aviso.setWordWrap(True)
        coluna.addWidget(self.aviso)

        self.corpo = QWidget()
        dentro = QVBoxLayout(self.corpo)
        dentro.setContentsMargins(0, 0, 0, 0)

        self.origem = self._idiomas("automático", IDIOMAS, controlador.traduzir_recebida)
        self._cabecalho(dentro, "Mensagem recebida", self.origem)
        self.texto = self._campo(dentro, "O texto lido aparece aqui e pode ser corrigido.")
        self.idioma = QComboBox()
        self.idioma.setToolTip("Idioma de leitura (pacotes instalados no Windows)")
        self.idioma.activated.connect(lambda _=0: controlador.definir_idioma(self.idioma.currentText()))
        self._linha(dentro, [("reler", "Reconhecer de novo", controlador.reler),
                             ("copiar", "Copiar", controlador.copiar)], self.idioma)

        self._cabecalho(dentro, "Tradução")
        self.traducao = self._campo(dentro, "A tradução para português aparece aqui.")
        self.traducao.setReadOnly(True)
        self._linha(dentro, [("ouvir", "Ouvir", controlador.ouvir),
                             ("traduzir", "Traduzir", controlador.traduzir_recebida),
                             ("responder", "Responder", controlador.alternar_resposta)])

        self.parte_resposta = QWidget()
        resposta = QVBoxLayout(self.parte_resposta)
        resposta.setContentsMargins(0, 0, 0, 0)
        self._cabecalho(resposta, "Minha resposta")
        self.resposta = self._campo(resposta, "Fale ou escreva em português e revise.")
        self._linha(resposta, [("microfone", "Falar", controlador.microfone),
                               ("limpar_resposta", "Limpar", controlador.limpar_resposta)])
        outros = {c: n for c, n in IDIOMAS.items() if c != "pt"}
        self.destino = self._idiomas("o idioma da mensagem", outros, controlador.traduzir_resposta)
        self._cabecalho(resposta, "Para enviar (responder em)", self.destino)
        self.envio = self._campo(resposta, "Copie e cole no jogo: o Simão não envia nada.")
        self._linha(resposta, [("copiar_resposta", "Copiar resposta", controlador.copiar_resposta),
                               ("ouvir_resposta", "Ouvir", controlador.ouvir_resposta),
                               ("traduzir_resposta", "Traduzir de novo", controlador.traduzir_resposta)])
        dentro.addWidget(self.parte_resposta)
        self.parte_resposta.hide()

        base = self._linha(dentro, [("limpar", "Limpar tudo", controlador.limpar_tudo),
                                    ("cancelar", "Cancelar", controlador.cancelar),
                                    ("cliques", "Cliques passam", controlador.alternar_cliques)])
        base.addWidget(QSizeGrip(self), 0, Qt.AlignBottom)
        coluna.addWidget(self.corpo, 1)
        self.botoes["copiar_resposta"].setEnabled(False)

    def _idiomas(self, primeiro, idiomas, ao_escolher) -> QComboBox:
        caixa = QComboBox()
        caixa.addItem(primeiro, "")
        for codigo, nome in idiomas.items():
            caixa.addItem(nome, codigo)
        caixa.activated.connect(lambda _=0: ao_escolher())
        return caixa

    def _cabecalho(self, coluna, titulo, extra=None):
        linha = QHBoxLayout()
        linha.addWidget(QLabel(titulo), 1)
        if extra:
            linha.addWidget(extra)
        coluna.addLayout(linha)

    def _campo(self, coluna, dica) -> QPlainTextEdit:
        campo = QPlainTextEdit()
        campo.setPlaceholderText(dica)
        campo.setTabChangesFocus(True)
        coluna.addWidget(campo, 1)
        return campo

    def _linha(self, coluna, botoes, extra=None) -> QHBoxLayout:
        linha = QHBoxLayout()
        if extra:
            linha.addWidget(extra)
        for chave, texto, acao in botoes:
            linha.addWidget(self._botao(chave, texto, acao))
        linha.addStretch(1)
        coluna.addLayout(linha)
        return linha

    def _botao(self, chave, texto, acao) -> QPushButton:
        botao = QPushButton(texto)
        botao.setFocusPolicy(Qt.NoFocus)
        botao.clicked.connect(lambda _=False: acao())
        self.botoes[chave] = botao
        return botao

    def mostrar_modo(self, compacto: bool):
        self.corpo.setVisible(not compacto)
        self.botoes["compacto"].setText("Expandir" if compacto else "Compacto")

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self._arraste = evento.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, evento):
        if self._arraste is not None:
            self.move(evento.globalPosition().toPoint() - self._arraste)

    def mouseReleaseEvent(self, _):
        self._arraste = None


class Controlador(QObject):
    _leu = Signal(int, str, str)  # rodada, texto, erro
    _achou_idiomas = Signal(list)
    _traduziu = Signal(str, int, object, str)  # campo, vez, Traducao, erro
    instalou = Signal(str, str)  # idioma, erro

    def __init__(self, arquivo: Path, seguranca, capturar=capturar_regiao, ler=ocr.reconhecer,
                 idiomas=ocr.idiomas, copiar=None, em_fundo=None, depois=None, parent=None, instalar=ocr.instalar):
        super().__init__(parent)
        self.arquivo, self.seguranca = Path(arquivo), seguranca
        self.capturar, self.ler, self.idiomas = capturar, ler, idiomas
        self._instalar, self.instalando = instalar, ""
        self._copiar = copiar or (lambda texto: QGuiApplication.clipboard().setText(texto))
        self.em_fundo = em_fundo or (lambda f: threading.Thread(target=f, daemon=True).start())
        self.depois = depois or (lambda f: QTimer.singleShot(150, f))  # a seleção some antes da captura
        self.ajustes = Ajustes.carregar(self.arquivo)
        self.ocupados: list[str] = []
        self.seletores: list[Seletor] = []
        self.lingua: list[str] = []
        self._teclas = None
        self._imagem = None  # a última região capturada, só enquanto puder ser relida
        self._rodada = 0
        self.origem = ""  # o idioma da mensagem recebida, para a resposta
        self.espera = lambda f: QTimer.singleShot(900, f)  # deixa terminar de digitar
        self._traduzir = self._falar = self._calar = self._ditar = self._calar_microfone = None
        self._ocupado = lambda: ""
        self._vez = {"recebida": 0, "resposta": 0, "ditado": 0}
        self._ditando = self._falou = self._relendo = False
        self.janela = Overlay(self)
        self.janela.texto.textChanged.connect(self._recebida_mudou)
        self.janela.resposta.textChanged.connect(self._resposta_mudou)
        self._traduziu.connect(self._traducao_chegou)
        self._leu.connect(self._resultado)
        self._achou_idiomas.connect(self._idiomas_chegaram)
        self._posicionar()
        self.janela.mostrar_modo(self.ajustes.compacto)
        self.janela.setWindowOpacity(self.ajustes.opacidade)

    # janela

    def _posicionar(self):
        a = self.ajustes
        self.janela.resize(a.largura, a.altura)
        ponto = QPoint(a.x, a.y) if a.x is not None and a.y is not None else None
        if ponto is None or QGuiApplication.screenAt(ponto) is None:  # monitor desligado ou mudado
            area = QGuiApplication.primaryScreen().availableGeometry()
            ponto = QPoint(max(area.x(), area.right() - a.largura - 24), area.y() + 24)
        self.janela.move(ponto)

    def _guardar(self):
        if self.janela.isVisible():
            self.ajustes.x, self.ajustes.y = self.janela.x(), self.janela.y()
            if not self.ajustes.compacto:
                self.ajustes.largura, self.ajustes.altura = self.janela.width(), self.janela.height()
        self.ajustes.salvar(self.arquivo)

    def mostrar(self):
        if not self.lingua:
            self.em_fundo(lambda: self._achou_idiomas.emit(self.idiomas()))
        self.janela.show()
        self.janela.raise_()

    def esconder(self):
        self._guardar()
        self._rodada += 1
        self._imagem = None
        self._fechar_selecao()
        self._parar_voz()
        self._esquecer()
        self.janela.parte_resposta.hide()
        self.janela.aviso.clear()
        self.janela.estado.setText("Aguardando")
        self.janela.hide()

    def alternar(self):
        if self.janela.isVisible():
            self.esconder()
        else:
            self.mostrar()

    def alternar_compacto(self):
        self._guardar()
        self.ajustes.compacto = not self.ajustes.compacto
        self.janela.mostrar_modo(self.ajustes.compacto)
        self.janela.resize(self.ajustes.largura, 0 if self.ajustes.compacto else self.ajustes.altura)
        self.ajustes.salvar(self.arquivo)

    def alternar_cliques(self):
        """Com os cliques passando, a janela não recebe o mouse: só o atalho desfaz."""
        visivel = self.janela.isVisible()
        passa = not self.janela.windowFlags() & Qt.WindowTransparentForInput
        self.janela.setWindowFlag(Qt.WindowTransparentForInput, bool(passa))
        self.janela.aviso.setText(
            f"Os cliques passam para o jogo. {self.ajustes.atalhos['cliques']} volta ao normal."
            if passa else "")
        if visivel:
            self.janela.show()

    def definir_opacidade(self, valor: float):
        self.ajustes.opacidade = min(1.0, max(0.3, valor))
        self.janela.setWindowOpacity(self.ajustes.opacidade)
        self.ajustes.salvar(self.arquivo)

    def definir_economia(self, ligada: bool):
        self.ajustes.economia = ligada
        if ligada:
            self._imagem = None
        self.ajustes.salvar(self.arquivo)

    def instalar(self, idioma: str):
        """Fica aqui, e não na tela de configuração, porque demora e ela pode ser fechada."""
        if self.instalando:
            return
        self.instalando = idioma

        def trabalho():
            erro = ""
            try:
                self._instalar(idioma)
                self._achou_idiomas.emit(self.idiomas())
            except ocr.ErroOCR as falha:
                erro = str(falha)
            except Exception as falha:  # noqa: BLE001 - o botão não pode ficar preso
                log.error("instalação de idioma quebrou: %s", registro.resumo(falha))
                erro = "A instalação falhou."
            self.instalando = ""
            self.instalou.emit(idioma, erro)

        self.em_fundo(trabalho)

    def definir(self, nome: str, valor):
        setattr(self.ajustes, nome, valor)
        self.ajustes.salvar(self.arquivo)

    def definir_idioma(self, idioma: str):
        self.ajustes.idioma = idioma
        self.ajustes.salvar(self.arquivo)

    def _idiomas_chegaram(self, lista: list):
        self.lingua = lista
        self.janela.idioma.clear()
        self.janela.idioma.addItems(lista)
        if self.ajustes.idioma in lista:
            self.janela.idioma.setCurrentText(self.ajustes.idioma)

    # captura e leitura

    def _permitido(self) -> bool:
        if self.seguranca.permitido("captura_tela"):
            return True
        self.mostrar()
        self._falhar("Sem permissão para ler a tela. Libere em Configurações, Permissões e segurança.")
        return False

    def _falhar(self, motivo: str):
        self.janela.estado.setText("Falha")
        self.janela.aviso.setText(motivo)

    def selecionar(self):
        if self.seletores or not self._permitido():
            return
        self.cancelar()
        self._guardar()
        self.janela.hide()
        for tela in QGuiApplication.screens():
            seletor = Seletor(tela, self.escolhida, self._desistiu)
            self.seletores.append(seletor)
            seletor.show()
        self.seletores[0].activateWindow()

    def _fechar_selecao(self):
        for seletor in self.seletores:
            seletor.hide()
            seletor.deleteLater()
        self.seletores = []

    def _desistiu(self):
        self._fechar_selecao()
        self.mostrar()

    def escolhida(self, area: QRect):
        self._fechar_selecao()
        if not self._permitido():
            return
        if area.width() < MINIMO or area.height() < MINIMO:
            self.mostrar()
            return
        self._rodada += 1
        rodada = self._rodada
        self.janela.hide()  # para o overlay não sair na própria captura
        self.depois(lambda: self._capturar(area, rodada))

    def _capturar(self, area: QRect, rodada: int):
        if rodada != self._rodada:
            return
        imagem = self.capturar(area)
        self.mostrar()
        self._parar_voz()
        self._esquecer()
        self._imagem = None
        if imagem is None or imagem.isNull() or _toda_preta(imagem):
            self._falhar("A captura veio toda preta. Jogo em tela cheia exclusiva não deixa capturar: "
                         "use o modo janela ou janela sem bordas.")
            return
        self._imagem = imagem
        self._ler(rodada)

    def _ler(self, rodada: int):
        png = _png(self._imagem)
        if self.ajustes.economia:
            self._imagem = None
        self.janela.estado.setText("Reconhecendo texto")
        self.janela.aviso.clear()
        preferido, conhecidos = self.ajustes.idioma, list(self.lingua)

        def trabalho():
            try:
                lista = conhecidos or self.idiomas()  # a lista pode ainda não ter chegado
                if not lista:
                    raise ocr.ErroOCR("Este Windows não tem pacote de leitura de texto. "
                                      "Veja Configurações, Overlay.")
                idioma = preferido if preferido in lista else lista[0]
                self._leu.emit(rodada, self.ler(png, idioma), "")
            except ocr.ErroOCR as erro:
                self._leu.emit(rodada, "", str(erro))

        self.em_fundo(trabalho)

    def _resultado(self, rodada: int, texto: str, erro: str):
        if rodada != self._rodada:
            return
        if erro:
            self._falhar(erro)
            return
        novo = texto != self.janela.texto.toPlainText()
        if novo:
            self.janela.texto.blockSignals(True)
            self.janela.texto.setPlainText(texto)
            self.janela.texto.blockSignals(False)
            self.janela.traducao.clear()
        self.janela.estado.setText("Concluído")
        relida = "Reconheci de novo." if self._relendo else ""
        self.janela.aviso.setText(relida if texto else "Não achei texto nessa região.")
        self._relendo = False
        if texto and self._sozinho() and (novo or not self.janela.traducao.toPlainText()):
            self.traduzir_recebida()

    def reler(self):
        if self._imagem is None:
            self.janela.aviso.setText("A imagem já foi descartada: selecione a região de novo.")
            return
        self._rodada += 1
        self._relendo = True
        self._ler(self._rodada)

    def cancelar(self):
        self._rodada += 1
        self._vez["recebida"] += 1
        self._vez["resposta"] += 1
        self._relendo = False
        self._fechar_selecao()
        self._parar_voz()
        self.janela.estado.setText("Aguardando")
        self.janela.aviso.clear()

    def copiar(self):
        texto = self.janela.texto.toPlainText()
        if texto:
            self._copiar(texto)
            self.janela.aviso.setText("Copiado.")

    # tradução

    def ligar_tradutor(self, traduzir):
        """traduzir(texto, destino, origem="", glossario="") -> Traducao."""
        self._traduzir = traduzir

    def _esquecer(self):
        for vez in self._vez:
            self._vez[vez] += 1
        j = self.janela
        for campo in (j.texto, j.traducao, j.resposta, j.envio):
            campo.blockSignals(True)
            campo.clear()
            campo.blockSignals(False)
        j.botoes["copiar_resposta"].setEnabled(False)
        self.origem = ""

    def _recebida_mudou(self):
        self.janela.traducao.clear()  # a tradução antiga não vale para o texto novo
        self._vez["recebida"] += 1
        vez = self._vez["recebida"]
        if self._sozinho():
            self.espera(lambda: vez == self._vez["recebida"] and self.traduzir_recebida())

    def _resposta_mudou(self):
        self.janela.envio.clear()
        self.janela.botoes["copiar_resposta"].setEnabled(False)
        self._vez["resposta"] += 1
        vez = self._vez["resposta"]
        if not self.ajustes.economia:
            self.espera(lambda: vez == self._vez["resposta"] and self.traduzir_resposta())

    def _sozinho(self) -> bool:
        return self.ajustes.traduzir_sozinho and not self.ajustes.economia  # economia poupa a cota

    def traduzir_recebida(self):
        texto = self.janela.texto.toPlainText().strip()
        if texto:
            self._pedir("recebida", texto, "pt", self.janela.origem.currentData())

    def traduzir_resposta(self):
        texto = self.janela.resposta.toPlainText().strip()
        if not texto:
            return
        destino = self.janela.destino.currentData() or self.janela.origem.currentData() or self.origem
        if not destino or destino == "pt":
            self.janela.aviso.setText("Escolha em “Responder em” o idioma da resposta.")
            return
        self._pedir("resposta", texto, destino, "pt")

    def _pedir(self, campo: str, texto: str, destino: str, origem: str):
        if not self._traduzir:
            return
        if not self.seguranca.permitido("internet"):
            self._falhar("Sem permissão para consultar a internet, que a tradução usa.")
            return
        self._vez[campo] += 1
        vez, glossario = self._vez[campo], self.ajustes.glossario
        (self.janela.traducao if campo == "recebida" else self.janela.envio).clear()
        if campo == "resposta":
            self.janela.botoes["copiar_resposta"].setEnabled(False)
        self.janela.estado.setText("Traduzindo")

        def trabalho():
            try:
                resultado = self._traduzir(texto, destino, origem=origem, glossario=glossario)
                self._traduziu.emit(campo, vez, resultado, "")
            except ErroTraducao as erro:
                self._traduziu.emit(campo, vez, None, str(erro))
            except Exception as erro:  # noqa: BLE001 - sem desfecho a tela ficaria em "Traduzindo"
                log.error("tradução quebrou: %s", registro.resumo(erro))
                self._traduziu.emit(campo, vez, None, "A tradução falhou. Tente de novo.")

        self.em_fundo(trabalho)

    def _traducao_chegou(self, campo: str, vez: int, resultado, erro: str):
        if vez != self._vez[campo]:
            return  # o texto mudou enquanto traduzia
        if erro:
            self._falhar(erro)
            return
        self.janela.estado.setText("Concluído")
        self.janela.aviso.clear()
        if campo == "recebida":
            self.origem = resultado.idioma
            self.janela.traducao.setPlainText(resultado.texto)
            if self.ajustes.ouvir_sozinho:
                self.ouvir()
        else:
            self.janela.envio.setPlainText(resultado.texto)
            self.janela.botoes["copiar_resposta"].setEnabled(True)

    # voz

    def ligar_voz(self, falar, calar, ditar, calar_microfone, ocupado=lambda: ""):
        self._falar, self._calar = falar, calar
        self._ditar, self._calar_microfone, self._ocupado = ditar, calar_microfone, ocupado

    def estado_do_microfone(self, texto: str):
        if self._ditando and texto == "entendendo...":
            self.janela.estado.setText("Transcrevendo")

    def _dizer(self, texto: str):
        if not texto or not self._falar:
            self.janela.aviso.setText("Ainda não há o que ouvir.")
            return
        self._falou = True
        self._falar(texto)

    def ouvir(self):
        self._dizer(self.janela.traducao.toPlainText())

    def ouvir_resposta(self):
        self._dizer(self.janela.envio.toPlainText())

    def _parar_voz(self):
        """Cala e fecha só o que o overlay abriu."""
        if self._falou and self._calar:
            self._calar()
        self._falou = False
        if self._ditando:
            self._ditando = False
            self._vez["ditado"] += 1
            self._calar_microfone()

    def alternar_resposta(self):
        aparece = not self.janela.parte_resposta.isVisibleTo(self.janela)
        self.janela.parte_resposta.setVisible(aparece)
        altura = self.ajustes.altura + (260 if aparece else 0)
        self.janela.resize(self.janela.width(), altura)

    def microfone(self):
        if self._ditando:
            self._parar_voz()
            self.janela.estado.setText("Aguardando")
            self.janela.aviso.clear()
            return
        motivo = self._ocupado() if self._ditar else "O microfone não está disponível."
        if motivo:
            self.mostrar()
            self.janela.aviso.setText(motivo)
            return
        self.mostrar()
        if not self.janela.parte_resposta.isVisibleTo(self.janela):
            self.alternar_resposta()
        if self._calar:
            self._calar()  # para o Simão não se ouvir
        self._ditando = True
        self._vez["ditado"] += 1
        vez = self._vez["ditado"]
        self.janela.estado.setText("Ouvindo")
        self.janela.aviso.setText("Fale em português. Aperte de novo para cancelar.")
        self._ditar(lambda texto: self._ouviu(vez, texto))

    def _ouviu(self, vez: int, texto: str):
        if vez != self._vez["ditado"]:
            return
        self._ditando = False
        if not texto:
            self.janela.estado.setText("Aguardando")
            self.janela.aviso.setText("Não ouvi nada. Confira o microfone e tente de novo.")
            return
        self.janela.estado.setText("Concluído")
        self.janela.aviso.clear()
        self.janela.resposta.setPlainText(texto)

    def limpar_resposta(self):
        """Para escrever ou falar outra: a mensagem recebida e o idioma dela ficam."""
        self._parar_voz()
        self._vez["resposta"] += 1
        j = self.janela
        for campo in (j.resposta, j.envio):
            campo.blockSignals(True)
            campo.clear()
            campo.blockSignals(False)
        j.botoes["copiar_resposta"].setEnabled(False)
        j.estado.setText("Aguardando")
        j.aviso.clear()
        j.activateWindow()
        j.resposta.setFocus()

    def limpar_tudo(self):
        self.cancelar()
        self._rodada += 1
        self._imagem = None
        self._esquecer()

    def copiar_resposta(self):
        texto = self.janela.envio.toPlainText()
        if texto:
            self._copiar(texto)
            self.janela.aviso.setText("Resposta copiada. Cole no jogo.")

    # atalhos

    def ligar_atalhos(self, teclas):
        self._teclas = teclas
        acoes = {"mostrar": self.alternar, "selecionar": self.selecionar, "cliques": self.alternar_cliques,
                 "copiar": self.copiar, "cancelar": self.cancelar, "microfone": self.microfone,
                 "ouvir": self.ouvir, "copiar_resposta": self.copiar_resposta}
        self.ocupados = teclas.registrar({n: (self.ajustes.atalhos[n], f) for n, f in acoes.items()})

    def definir_atalhos(self, novos: dict):
        self.ajustes.atalhos = dict(novos)
        self.ajustes.salvar(self.arquivo)
        if self._teclas:
            self.ligar_atalhos(self._teclas)

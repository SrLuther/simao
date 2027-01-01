"""Configurações do overlay: aparência, atalhos e o pacote de leitura de texto do Windows."""
from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .. import atalhos, ocr

LINKS = {
    "Como gerenciar idiomas no Windows (Microsoft, em inglês)":
        "https://support.microsoft.com/en-us/windows/hardware/input-devices/"
        "manage-the-language-and-keyboard-input-layout-settings-in-windows",
    "Instalar só o pacote de leitura, por PowerShell (Microsoft, em inglês)":
        "https://learn.microsoft.com/en-us/windows/powertoys/text-extractor",
}
_EXPLICACAO = (
    "O Simão lê o texto da tela com o leitor que vem no Windows, sem enviar a imagem a ninguém. Ele só lê "
    "bem os idiomas cujo pacote de leitura está instalado. Com o português dá para ler inglês, espanhol e "
    "outras línguas de letras latinas, com alguns erros. Para russo, chinês, japonês, coreano, árabe e "
    "outros alfabetos, o pacote daquele idioma é necessário. Há dois jeitos de instalar: pelo botão "
    "abaixo, que pede a confirmação de administrador do Windows e baixa só o pacote de leitura; ou à mão, "
    "abrindo os idiomas do Windows e usando Adicionar um idioma. Nada é instalado sem você mandar."
)


class DialogoOverlay(QDialog):
    _achou = Signal(list)

    def __init__(self, controlador, parent=None, abrir=None):
        super().__init__(parent)
        self.controlador = controlador
        abrir = abrir or (lambda url: QDesktopServices.openUrl(QUrl(url)))
        self.setWindowTitle("Overlay para jogos")
        self.setMinimumWidth(520)
        self.resize(560, 700)
        fora = QVBoxLayout(self)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        corpo = QWidget()
        rolagem.setWidget(corpo)
        fora.addWidget(rolagem)
        coluna = QVBoxLayout(corpo)
        coluna.addWidget(self._texto("Uma janela por cima do jogo para ler um trecho da tela que você marcar. "
                                     "Funciona em modo janela e janela sem bordas; em tela cheia exclusiva "
                                     "pode não aparecer. Cada jogo e anticheat tem suas regras: confira antes."))
        formulario = QFormLayout()
        mostrar = QPushButton("Mostrar ou ocultar agora")
        mostrar.clicked.connect(lambda _=False: controlador.alternar())
        formulario.addRow(mostrar)
        self.opacidade = QSlider(Qt.Horizontal)
        self.opacidade.setRange(30, 100)
        self.opacidade.setValue(round(controlador.ajustes.opacidade * 100))
        self.opacidade.valueChanged.connect(lambda v: controlador.definir_opacidade(v / 100))
        formulario.addRow("Opacidade", self.opacidade)
        self.economia = QCheckBox("Economia: descartar a imagem e só traduzir quando eu pedir")
        self.economia.setChecked(controlador.ajustes.economia)
        self.economia.toggled.connect(controlador.definir_economia)
        formulario.addRow(self.economia)
        self.traduzir_sozinho = QCheckBox("Traduzir sozinho o que for lido")
        self.traduzir_sozinho.setChecked(controlador.ajustes.traduzir_sozinho)
        self.traduzir_sozinho.toggled.connect(lambda v: controlador.definir("traduzir_sozinho", v))
        formulario.addRow(self.traduzir_sozinho)
        self.ouvir_sozinho = QCheckBox("Ler a tradução em voz alta sozinho")
        self.ouvir_sozinho.setChecked(controlador.ajustes.ouvir_sozinho)
        self.ouvir_sozinho.toggled.connect(lambda v: controlador.definir("ouvir_sozinho", v))
        formulario.addRow(self.ouvir_sozinho)
        formulario.addRow(self._texto(
            "Para traduzir, o texto lido e a sua resposta vão ao Gemini ou à Nvidia. A voz natural envia o "
            "texto ao Google, e a transcrição da sua fala pode enviar o áudio, conforme as Configurações. A "
            "imagem da tela nunca sai do computador, e nenhum histórico de traduções é guardado."))
        self.glossario = QPlainTextEdit(controlador.ajustes.glossario)
        self.glossario.setPlaceholderText("Uma por linha, por exemplo:\ntame = domar\nwipe = perder a base")
        self.glossario.setFixedHeight(90)
        self.glossario.textChanged.connect(
            lambda: controlador.definir("glossario", self.glossario.toPlainText()))
        formulario.addRow("Glossário do jogo", self.glossario)
        self.teclas = {}
        for acao, rotulo in atalhos.ACOES.items():
            self.teclas[acao] = QLineEdit(controlador.ajustes.atalhos[acao])
            formulario.addRow(rotulo, self.teclas[acao])
        gravar = QPushButton("Salvar atalhos")
        gravar.clicked.connect(lambda _=False: self.salvar_atalhos())
        formulario.addRow(gravar)
        coluna.addLayout(formulario)
        self.aviso = self._texto("")
        coluna.addWidget(self.aviso)

        coluna.addWidget(self._texto("Leitura de outros idiomas"))
        self.explicacao = self._texto(_EXPLICACAO)
        coluna.addWidget(self.explicacao)
        self.idiomas = self._texto("Verificando os pacotes instalados...")
        coluna.addWidget(self.idiomas)
        self.lista = QListWidget()
        self.lista.setFixedHeight(190)
        coluna.addWidget(self.lista)
        self.pacote = QComboBox()
        for codigo, nome in ocr.PACOTES.items():
            self.pacote.addItem(f"{nome} ({codigo})", codigo)
        coluna.addWidget(self.pacote)
        self.botao_instalar = QPushButton("Instalar pacote de leitura")
        self.botao_instalar.clicked.connect(lambda _=False: self._instalar())
        coluna.addWidget(self.botao_instalar)
        self.resultado = self._texto("")
        coluna.addWidget(self.resultado)
        coluna.addWidget(self._texto("Ou instale à mão:"))
        self.botao_idiomas = QPushButton("Abrir idiomas do Windows")
        self.botao_idiomas.clicked.connect(lambda _=False: abrir("ms-settings:regionlanguage"))
        coluna.addWidget(self.botao_idiomas)
        self.links = QLabel("<br>".join(f'<a href="{url}">{nome}</a>' for nome, url in LINKS.items()))
        self.links.setOpenExternalLinks(True)
        self.links.setWordWrap(True)
        coluna.addWidget(self.links)
        for botao in self.findChildren(QPushButton):
            botao.setAutoDefault(False)

        self._achou.connect(self._mostrar_idiomas)
        controlador.instalou.connect(self._instalou)
        if controlador.instalando:
            self._ocupar(controlador.instalando)
        controlador.em_fundo(lambda: self._achou.emit(controlador.idiomas()))
        self._mostrar_ocupados()

    def _texto(self, texto: str) -> QLabel:
        rotulo = QLabel(texto)
        rotulo.setTextFormat(Qt.PlainText)
        rotulo.setWordWrap(True)
        return rotulo

    def _ocupar(self, idioma: str):
        self.botao_instalar.setEnabled(False)
        self.resultado.setText(f"Instalando {idioma}. Confirme na janela do Windows; pode levar alguns minutos.")

    def _instalar(self):
        idioma = self.pacote.currentData()
        self._ocupar(idioma)
        self.controlador.instalar(idioma)

    def _instalou(self, idioma: str, erro: str):
        self.botao_instalar.setEnabled(True)
        lista = self.controlador.lingua
        if lista:
            self._mostrar_idiomas(lista)
        if erro:
            self.resultado.setText(erro)
        elif idioma in lista:
            self.resultado.setText(f"{idioma} instalado. Escolha-o na caixa de idioma do overlay.")
        else:
            self.resultado.setText(f"O Windows terminou, mas {idioma} ainda não aparece. Reinicie o computador.")

    def _mostrar_idiomas(self, lista: list):
        self.idiomas.setText("Instalados neste computador: " + (", ".join(lista) or "nenhum") + ".")
        self.lista.clear()
        for i, (codigo, nome) in enumerate(ocr.PACOTES.items()):
            tem = codigo in lista
            self.lista.addItem(f"{'✔' if tem else '✘'} {nome} ({codigo}): {'instalado' if tem else 'não instalado'}")
            self.pacote.setItemText(i, f"{nome} ({codigo})" + (": instalado" if tem else ""))
        for codigo in lista:  # os que vieram do Windows e o botão não instala, como o português
            if codigo not in ocr.PACOTES:
                self.lista.insertItem(0, f"✔ {codigo}: instalado")

    def _mostrar_ocupados(self):
        ocupados = [atalhos.ACOES[n] for n in self.controlador.ocupados]
        self.aviso.setText("Outro programa já usa o atalho de: " + "; ".join(ocupados) + "." if ocupados else "")

    def salvar_atalhos(self):
        novos = {acao: campo.text().strip() for acao, campo in self.teclas.items()}
        problemas = atalhos.conflitos(novos)
        if problemas:
            self.aviso.setText("Conflito, nada foi salvo. " + "; ".join(
                f"{atalhos.ACOES[a]}: {motivo}" for a, motivo in problemas.items()) + ".")
            return
        self.controlador.definir_atalhos(novos)
        self._mostrar_ocupados()
        if not self.controlador.ocupados:
            self.aviso.setText("Atalhos salvos.")

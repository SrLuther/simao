"""Janela de configurações: nome, chaves, opções e memória."""
import logging
import os
import tempfile
import threading

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, arquivos, chaves, registro
from .. import remoto as acesso_remoto
from ..configuracao import Config, homologacao, salvar
from ..voz.natural import VOZES
from ..nucleo import PADRAO
from ..ia import PROVEDORES
from .agenda import DialogoGoogle
from .motores import DialogoMotores
from .overlay_config import DialogoOverlay
from .permissoes import DialogoPermissoes


_BARRA = """QScrollBar:vertical { width: 10px; background: transparent; }
QScrollBar::handle:vertical { background: rgba(128, 128, 150, 110); border-radius: 5px; min-height: 32px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }"""


class _Conteudo(QWidget):
    """Garante a altura que os textos quebrados em linhas pedem; sem isso eles saem cortados."""

    def event(self, evento):
        tratado = super().event(evento)
        if evento.type() in (QEvent.Resize, QEvent.LayoutRequest) and self.layout():
            altura = self.layout().totalHeightForWidth(self.width())
            if altura != self.minimumHeight():
                self.setMinimumHeight(altura)
        return tratado


class DialogoConfiguracoes(QDialog):
    baixou = Signal(object)
    baixou_remoto = Signal(object)
    testou = Signal(str, bool, str)

    def __init__(self, config: Config, memoria, parent=None, gravar=salvar, vozes=(), atalho=None,
                 agenda=None, remoto=None, testar=chaves.testar, seguranca=None, catalogo=PADRAO,
                 overlay=None, ia=None):
        super().__init__(parent)
        self.config, self.memoria, self._gravar = config, memoria, gravar
        self.remoto = remoto or acesso_remoto.Remoto()
        self.setWindowTitle("Configurações do Simão")

        self.nome = QLineEdit(config.nome_usuario)
        self.cidade = QLineEdit(config.cidade)
        self.cidade.setPlaceholderText("vazio: descobrir pela internet")
        self.nvidia = self._campo_chave(config.chave_nvidia)
        self.gemini = self._campo_chave(config.chave_gemini)
        self._testar = testar
        self.testar_nvidia, self.resultado_nvidia = self._teste_da_chave("nvidia", self.nvidia)
        self.testar_gemini, self.resultado_gemini = self._teste_da_chave("gemini", self.gemini)
        self.testou.connect(self._testou)
        self.preferido = QComboBox()
        for codigo, dados in PROVEDORES.items():
            self.preferido.addItem(dados["nome"], codigo)
        self.preferido.setCurrentIndex(self.preferido.findData(config.provedor_preferido))
        self.tema = QComboBox()
        self.tema.addItem("Pantera", "pantera")
        self.tema.addItem("Claro", "claro")
        self.tema.addItem("Escuro", "escuro")
        self.tema.setCurrentIndex(self.tema.findData(config.tema))
        self.voz = QComboBox()
        for nome in vozes or [config.voz]:
            self.voz.addItem(nome.replace("Microsoft ", ""), nome)
        self.voz.setCurrentIndex(max(self.voz.findData(config.voz), 0))
        self.voz_natural = QComboBox()
        self.voz_natural.addItems(VOZES)
        self.voz_natural.setCurrentText(config.voz_natural)
        self.chamado = QCheckBox('Atender quando eu disser "Simão" (o microfone fica aberto)')
        self.chamado.setChecked(config.chamado_ligado)
        self.vocabulario = QLineEdit(config.vocabulario)
        self.vocabulario.setPlaceholderText("nomes e lugares, separados por vírgula")
        self.transcritor = QComboBox()
        self.transcritor.addItem("Este computador (o áudio não sai)", "computador")
        self.transcritor.addItem("Google (o áudio é enviado)", "google")
        self.transcritor.setCurrentIndex(max(self.transcritor.findData(config.transcritor), 0))
        self.interromper = QCheckBox("Na conversa ao vivo, interromper falando (só com fone)")
        self.interromper.setChecked(config.interromper_falando)
        self.iniciar = QCheckBox("Iniciar junto com o Windows")
        self.iniciar.setChecked(config.iniciar_com_windows)
        self.lembrar = QCheckBox("Deixar o Simão aprender sobre mim (memória)")
        self.lembrar.setChecked(config.memoria_ligada)

        self.estado_arquivos = QLabel()
        self.estado_arquivos.setWordWrap(True)
        self.instalar = QPushButton("Instalar RustyFiles")
        self.instalar.clicked.connect(self._instalar)
        self.baixou.connect(self._baixou)

        self.estado_remoto = QLabel()
        self.estado_remoto.setWordWrap(True)
        self.instalar_remoto = QPushButton("Instalar TailRemote")
        self.instalar_remoto.clicked.connect(self._instalar_remoto)
        self.baixou_remoto.connect(self._baixou_remoto)

        aviso = QLabel("No plano gratuito do Gemini, o Google pode usar o que for enviado para "
                       "melhorar produtos, e revisores humanos podem ler. Não diga nada sigiloso.")
        aviso.setWordWrap(True)

        formulario = QFormLayout()
        formulario.setRowWrapPolicy(QFormLayout.WrapLongRows)  # em tela estreita, o rótulo vai para cima
        formulario.addRow("Como quer ser chamado", self.nome)
        formulario.addRow("Cidade (previsão do tempo)", self.cidade)
        for provedor, rotulo, campo in (("nvidia", "Chave da Nvidia", self.nvidia),
                                        ("gemini", "Chave do Gemini", self.gemini)):
            linha = QHBoxLayout()
            linha.addWidget(campo, 1)
            linha.addWidget(getattr(self, f"testar_{provedor}"))
            formulario.addRow(rotulo, linha)
            formulario.addRow("", getattr(self, f"resultado_{provedor}"))
        formulario.addRow(aviso)
        formulario.addRow("Usar primeiro", self.preferido)
        if ia:
            botao_motores = QPushButton("Motores de IA")
            botao_motores.clicked.connect(lambda: DialogoMotores(ia, self).exec())
            formulario.addRow("Outros provedores", botao_motores)
        formulario.addRow("Palavras que ele deve acertar", self.vocabulario)
        formulario.addRow("Quem transcreve o botão Falar", self.transcritor)
        formulario.addRow("Aparência", self.tema)
        formulario.addRow("Voz natural (Gemini)", self.voz_natural)
        formulario.addRow("Voz de reserva (Windows)", self.voz)
        if atalho:
            botao_atalho = QPushButton("Criar atalho na área de trabalho")
            botao_atalho.clicked.connect(atalho)
            formulario.addRow("", botao_atalho)

        formulario.addRow("Gerenciador de arquivos", self.estado_arquivos)
        formulario.addRow("", self.instalar)
        self._ver_arquivos()
        if agenda and agenda.google:
            botao_google = QPushButton("Google Agenda: conectar ou desconectar")
            botao_google.clicked.connect(lambda: DialogoGoogle(agenda, self).exec())
            formulario.addRow("Agenda", botao_google)

        if seguranca:
            botao_permissoes = QPushButton("Permissões e segurança")
            botao_permissoes.clicked.connect(lambda: DialogoPermissoes(seguranca, catalogo, self).exec())
            formulario.addRow("Segurança", botao_permissoes)

        if overlay:
            botao_overlay = QPushButton("Overlay para jogos")
            botao_overlay.clicked.connect(lambda: DialogoOverlay(overlay, self).exec())
            formulario.addRow("Jogos", botao_overlay)

        formulario.addRow("Acesso remoto", self.estado_remoto)
        formulario.addRow("", self.instalar_remoto)
        self._ver_remoto()

        self.fatos = QListWidget()
        botoes_memoria = QHBoxLayout()
        for rotulo, acao in (("Corrigir", self._corrigir), ("Apagar", self._apagar),
                             ("Apagar tudo", self._apagar_tudo)):
            botao = QPushButton(rotulo)
            botao.clicked.connect(acao)
            botoes_memoria.addWidget(botao)

        caixa = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        caixa.button(QDialogButtonBox.Save).setText("Salvar")
        caixa.button(QDialogButtonBox.Cancel).setText("Cancelar")
        caixa.accepted.connect(self.accept)
        caixa.rejected.connect(self.reject)

        conteudo = _Conteudo()
        self.corpo = QVBoxLayout(conteudo)
        if homologacao():
            self.iniciar.setEnabled(False)
            teste = QLabel("Versão de homologação: os dados ficam separados e o início com o Windows não muda.")
            teste.setWordWrap(True)
            self.corpo.addWidget(teste)
        self.corpo.addLayout(formulario)
        for opcao in (self.chamado, self.interromper, self.iniciar, self.lembrar):
            self.corpo.addWidget(opcao)
        self.corpo.addWidget(QLabel("O que o Simão lembra de você:"))
        self.corpo.addWidget(self.fatos)
        self.corpo.addLayout(botoes_memoria)
        versao = QLabel(f"Simão, versão {__version__}")
        versao.setObjectName("suave")
        self.corpo.addWidget(versao)
        self._listar()
        self._montar(conteudo, caixa)

    def _montar(self, conteudo, caixa):
        """O conteúdo rola; Salvar e Cancelar ficam sempre à vista, e a janela cabe na tela."""
        area = QScrollArea()
        area.setFrameShape(QFrame.NoFrame)
        area.setWidgetResizable(True)
        area.setWidget(conteudo)
        area.verticalScrollBar().setStyleSheet(_BARRA)
        conteudo.setAutoFillBackground(False)
        area.viewport().setAutoFillBackground(False)
        coluna = QVBoxLayout(self)
        coluna.addWidget(area, 1)
        coluna.addWidget(caixa)
        tela = self.screen().availableGeometry()
        largura = conteudo.minimumSizeHint().width() + area.verticalScrollBar().sizeHint().width() + 24
        self.setMinimumWidth(min(largura, tela.width()))
        largura = min(max(largura, 560), tela.width())
        altura = conteudo.layout().totalHeightForWidth(largura - 24) + caixa.sizeHint().height() + 36
        self.resize(largura, min(altura, int(tela.height() * 0.9)))

    def _ver_arquivos(self):
        achado = arquivos.localizar()
        self.estado_arquivos.setText("RustyFiles instalado: o Simão abre as pastas nele. Tudo certo!"
                                     if achado else "RustyFiles não instalado. As pastas abrem no Explorador.")
        self.instalar.setVisible(not achado)

    def _instalar(self):
        resposta = QMessageBox.warning(self, "Instalar o RustyFiles", arquivos.AVISO,
                                       QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if resposta != QMessageBox.Yes:
            return
        self.instalar.setEnabled(False)
        self.estado_arquivos.setText("Baixando do endereço oficial...")

        def tarefa():
            try:
                resultado = arquivos.baixar_instalador(tempfile.mkdtemp(prefix="simao-"))
            except arquivos.ErroArquivos as erro:
                resultado = erro
            self.baixou.emit(resultado)

        threading.Thread(target=tarefa, daemon=True).start()

    def _baixou(self, resultado):
        self.instalar.setEnabled(True)
        if isinstance(resultado, Exception):
            self.estado_arquivos.setText(str(resultado))
            return
        try:
            os.startfile(resultado)
            self.estado_arquivos.setText("Instalador aberto. Quando terminar, abra as configurações de novo.")
        except OSError:
            self.estado_arquivos.setText("O Windows bloqueou o instalador.")

    def _ver_remoto(self):
        achado = self.remoto.localizar()
        self.estado_remoto.setText('TailRemote instalado. Peça: "ligar o acesso remoto".' if achado
                                   else "TailRemote não instalado.")
        self.instalar_remoto.setVisible(not achado)

    def _instalar_remoto(self):
        resposta = QMessageBox.warning(self, "Instalar o TailRemote", acesso_remoto.AVISO,
                                       QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if resposta != QMessageBox.Yes:
            return
        self.instalar_remoto.setEnabled(False)
        self.estado_remoto.setText("Conferindo o Tailscale e baixando do endereço oficial...")

        def tarefa():
            try:
                # sem o Tailscale, o TailRemote se instala abrindo o acesso pela rede local
                problema = self.remoto.problema_tailscale(certificados=False)
                resultado = (acesso_remoto.ErroRemoto(problema) if problema
                             else acesso_remoto.baixar_instalador(tempfile.mkdtemp(prefix="simao-")))
            except acesso_remoto.ErroRemoto as erro:
                resultado = erro
            self.baixou_remoto.emit(resultado)

        threading.Thread(target=tarefa, daemon=True).start()

    def _baixou_remoto(self, resultado):
        self.instalar_remoto.setEnabled(True)
        if isinstance(resultado, Exception):
            self.estado_remoto.setText(str(resultado))
            return
        try:
            os.startfile(resultado)
            self.estado_remoto.setText("Instalador aberto. Desmarque o desbloqueio remoto. Quando terminar, "
                                       "abra as configurações de novo.")
        except OSError:
            self.estado_remoto.setText("O Windows bloqueou o instalador.")

    @staticmethod
    def _campo_chave(valor):
        campo = QLineEdit(valor)
        campo.setEchoMode(QLineEdit.Password)
        campo.setPlaceholderText("cole a chave aqui")
        return campo

    def _teste_da_chave(self, provedor, campo):
        botao, resultado = QPushButton("Testar"), QLabel()
        botao.setAutoDefault(False)
        resultado.setWordWrap(True)
        resultado.hide()  # só ocupa lugar quando tem o que dizer

        def clicou():
            chave = campo.text()
            registro.esconder(chave)
            modelo = self.config.modelos.get(provedor, {}).get("texto", "")
            botao.setEnabled(False)
            resultado.setText("Testando...")
            resultado.show()

            def tarefa():
                try:
                    certo, frase = self._testar(provedor, chave, modelo)
                except Exception:  # noqa: BLE001 - o botão não pode ficar preso
                    logging.getLogger(__name__).exception("falha ao testar a chave")
                    certo, frase = False, "Não consegui testar agora."
                self.testou.emit(provedor, certo, frase)

            threading.Thread(target=tarefa, daemon=True).start()

        botao.clicked.connect(clicou)
        campo.textChanged.connect(lambda _: (resultado.clear(), resultado.hide()))
        return botao, resultado

    def _testou(self, provedor: str, certo: bool, frase: str):
        getattr(self, f"testar_{provedor}").setEnabled(True)
        getattr(self, f"resultado_{provedor}").setText(frase)

    def _listar(self):
        self.fatos.clear()
        for fato in self.memoria.listar():
            item = QListWidgetItem(fato.texto)
            item.setData(Qt.UserRole, fato.id)
            self.fatos.addItem(item)

    def _corrigir(self):
        item = self.fatos.currentItem()
        if item:
            texto, ok = QInputDialog.getText(self, "Corrigir", "O certo é:", text=item.text())
            if ok:
                self.memoria.corrigir(item.data(Qt.UserRole), texto)
                self._listar()

    def _apagar(self):
        item = self.fatos.currentItem()
        if item:
            self.memoria.apagar(item.data(Qt.UserRole))
            self._listar()

    def _apagar_tudo(self):
        if QMessageBox.question(self, "Memória", "Apagar tudo o que o Simão lembra?") == QMessageBox.Yes:
            self.memoria.apagar_tudo()
            self._listar()

    def accept(self):
        c = self.config
        c.nome_usuario = self.nome.text().strip()
        c.cidade = self.cidade.text().strip()
        c.chave_nvidia = self.nvidia.text().strip()
        c.chave_gemini = self.gemini.text().strip()
        c.provedor_preferido = self.preferido.currentData()
        c.chamado_ligado = self.chamado.isChecked()
        c.interromper_falando = self.interromper.isChecked()
        c.vocabulario = self.vocabulario.text().strip()
        c.transcritor = self.transcritor.currentData()
        c.iniciar_com_windows = self.iniciar.isChecked()
        c.memoria_ligada = self.lembrar.isChecked()
        c.tema = self.tema.currentData()
        c.voz = self.voz.currentData()
        c.voz_natural = self.voz_natural.currentText()
        self._gravar(c)
        super().accept()

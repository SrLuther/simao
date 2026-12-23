"""O que o acesso remoto mostra na tela: a caixa de confirmação e o aviso de que está ligado."""
import threading

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QLabel, QMessageBox

from ..remoto import Estado

CONFIRMAR = (
    "Ligar o acesso remoto?\n\n"
    "Quem estiver na sua rede Tailscale (inclusive quem você compartilhou a máquina) poderá ter controle "
    "total deste computador, sem senha.\n\n"
    "Depois de ligado, o TailRemote pode voltar sozinho quando o Windows iniciar. Para evitar, desative "
    "\"Iniciar com o Windows\" no painel dele.")


class AcessoRemoto(QObject):
    perguntou = Signal(object)
    viu = Signal(object)
    limite_ms = 2 * 60 * 1000  # sem resposta, vale "não"

    def __init__(self, janela, remoto):
        super().__init__(janela)
        self.janela, self.remoto = janela, remoto
        self.aviso = QLabel()
        self.aviso.setTextFormat(Qt.PlainText)
        self.aviso.setWordWrap(True)
        self.aviso.setFixedWidth(178)
        self.aviso.setAlignment(Qt.AlignCenter)
        self.aviso.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.aviso.setStyleSheet("background: #b3261e; color: white; font-weight: 600; padding: 8px; "
                                 "border-radius: 8px;")
        self.aviso.hide()
        self._perguntando = self._vendo = False
        self._ligado, self._voltas = False, 0
        self.perguntou.connect(self._atender)
        self.viu.connect(self.mostrar)
        remoto.confirmar = self.confirmar
        relogio = QTimer(self)
        relogio.timeout.connect(self.verificar)
        relogio.start(5000)
        self.verificar()

    def confirmar(self) -> bool:
        """Chamada pela conversa, de outro fio: só o clique em "Sim" devolve True."""
        if QThread.currentThread() == self.thread():
            return self._perguntar()
        pedido = {"pronto": threading.Event(), "sim": False}
        self.perguntou.emit(pedido)
        pedido["pronto"].wait()
        return pedido["sim"]

    def _atender(self, pedido):
        try:
            pedido["sim"] = self._perguntar()
        finally:
            pedido["pronto"].set()

    def caixa(self) -> QMessageBox:
        caixa = QMessageBox(QMessageBox.Warning, "Acesso remoto", CONFIRMAR,
                            QMessageBox.Yes | QMessageBox.No, self.janela)
        caixa.setTextFormat(Qt.PlainText)
        caixa.button(QMessageBox.Yes).setText("Sim, ligar")
        caixa.button(QMessageBox.No).setText("Não")
        caixa.setDefaultButton(QMessageBox.No)
        caixa.setEscapeButton(QMessageBox.No)
        caixa.setWindowFlag(Qt.WindowStaysOnTopHint)
        return caixa

    def _perguntar(self) -> bool:
        if self._perguntando:
            return False
        self._perguntando = True
        try:
            caixa = self.caixa()
            QTimer.singleShot(self.limite_ms, caixa, caixa.reject)
            if self.janela.isMinimized():
                self.janela.showNormal()
            caixa.exec()
            return caixa.clickedButton() is caixa.button(QMessageBox.Yes)
        finally:
            self._perguntando = False

    def verificar(self):
        """Olha o estado de verdade, também para o que foi ligado por fora do Simão."""
        if self._vendo:
            return
        self._vendo = True
        threading.Thread(target=self._olhar, daemon=True).start()

    def _olhar(self):
        try:
            if not self.remoto.ativo():
                self._ligado = False
                self.viu.emit(Estado(False))
                return
            # o endereço sai do programa, que é lento: pede ao ligar e depois uma vez por minuto
            if not self._ligado:
                self.viu.emit(Estado(True))
                self._voltas = 0
            if self._voltas % 12 == 0:
                estado = self.remoto.consultar()
                self.viu.emit(estado)
                self._ligado = estado.ligado
            self._voltas += 1
        except RuntimeError:
            pass  # a janela fechou no meio
        finally:
            self._vendo = False

    def mostrar(self, estado: Estado):
        if estado.ligado:
            texto = "⚠ ACESSO REMOTO LIGADO"
            if estado.rede_local:
                texto += "\nREDE LOCAL ABERTA: desligue"
            if estado.endereco:
                texto += f"\n{estado.endereco}"
            self.aviso.setText(texto)
        self.aviso.setVisible(estado.ligado)

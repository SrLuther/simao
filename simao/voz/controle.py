"""Liga botão, escuta e fala."""
from PySide6.QtCore import QObject, Signal


class ControleVoz(QObject):
    pedido = Signal(str)
    estado = Signal(str)
    erro = Signal(str)

    def __init__(self, saida, escuta):
        super().__init__()
        self.saida, self.escuta = saida, escuta
        escuta.ouviu.connect(self._ouviu)
        escuta.estado.connect(self.estado)
        escuta.erro.connect(self.erro)
        saida.terminou.connect(self._terminou)

    def _terminou(self):
        # parar a voz anterior também avisa "terminou"; só reabre se não vem mais fala
        if not (getattr(self.saida, "falando", False) or getattr(self.saida, "preparando", False)):
            self.escuta.pausar(False)

    def apertar_botao(self):
        self.saida.parar()
        self.escuta.pausar(False)  # fala interrompida não avisa que terminou
        self.escuta.escutar()

    def falar(self, texto: str):
        if getattr(self.escuta, "ouvindo_botao", False):
            return  # a pessoa está falando; a resposta fica só na tela
        self.saida.falar(texto)
        self.escuta.pausar(True)  # depois: ao trocar de fala, a anterior avisa "terminou"
        if not getattr(self.saida, "disponivel", True):
            self.escuta.pausar(False)

    def _ouviu(self, texto: str):
        if texto:
            self.pedido.emit(texto)
        else:  # só chamou pelo nome
            self.estado.emit("oi! pode falar")
            self.escuta.escutar()

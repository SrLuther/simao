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
        saida.terminou.connect(lambda: escuta.pausar(False))

    def apertar_botao(self):
        self.saida.parar()
        self.escuta.pausar(False)  # fala interrompida não avisa que terminou
        self.escuta.escutar()

    def falar(self, texto: str):
        if getattr(self.escuta, "ouvindo_botao", False):
            return  # a pessoa está falando; a resposta fica só na tela
        self.escuta.pausar(True)
        self.saida.falar(texto)
        if not getattr(self.saida, "disponivel", True):
            self.escuta.pausar(False)

    def _ouviu(self, texto: str):
        if texto:
            self.pedido.emit(texto)
        else:  # só chamou pelo nome
            self.estado.emit("oi! pode falar")
            self.escuta.escutar()

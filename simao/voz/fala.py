"""Voz do Simão: vozes em português do Brasil do próprio Windows."""
from PySide6.QtCore import QLocale, QObject, Signal
from PySide6.QtTextToSpeech import QTextToSpeech


def escolher_voz(nomes: list[str], preferida: str) -> int:
    return nomes.index(preferida) if preferida in nomes else 0


class VozSaida(QObject):
    terminou = Signal()
    comecou = Signal()

    def __init__(self, preferida: str = "", motor: str = "winrt"):
        super().__init__()
        self._tts = QTextToSpeech(motor, self)
        brasil = QLocale(QLocale.Portuguese, QLocale.Brazil)
        self.disponivel = any(l.name() == "pt_BR" for l in self._tts.availableLocales())
        if self.disponivel:
            self._tts.setLocale(brasil)
            self.usar(preferida)
        self._tts.stateChanged.connect(self._mudou)

    def nomes(self) -> list[str]:
        return [v.name() for v in self._tts.availableVoices()] if self.disponivel else []

    def usar(self, preferida: str):
        vozes = self._tts.availableVoices()
        if self.disponivel and vozes:
            self._tts.setVoice(vozes[escolher_voz([v.name() for v in vozes], preferida)])

    def falar(self, texto: str):
        if self.disponivel and texto:
            self.comecou.emit()
            self._tts.say(texto)

    def parar(self):
        self._tts.stop()

    @property
    def falando(self) -> bool:
        return self._tts.state() == QTextToSpeech.State.Speaking

    def _mudou(self, estado):
        if estado in (QTextToSpeech.State.Ready, QTextToSpeech.State.Error):
            self.terminou.emit()

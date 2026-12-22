"""Voz natural (Gemini) para as respostas do modo de texto, com a do Windows de reserva."""
import base64
import io
import threading
import wave

from PySide6.QtCore import QObject, Signal

MODELOS = ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts")
VOZES = ["Puck", "Kore", "Charon", "Aoede", "Fenrir", "Leda", "Orus", "Zephyr", "Sulafat", "Achird"]


def _sintetizar(texto: str, voz: str, chave: str) -> bytes:
    from google import genai

    cliente = genai.Client(api_key=chave, http_options={"api_version": "v1beta", "timeout": 30000})
    erro = None
    for modelo in MODELOS:
        try:
            r = cliente.interactions.create(
                model=modelo,
                input=[{"type": "user_input", "content": [{"type": "text", "text": texto}]}],
                response_format={"type": "audio"},
                generation_config={"speech_config": [{"voice": voz}]})
            return base64.b64decode(r.output_audio.data)
        except Exception as e:  # cota ou modelo fora do ar: tenta o próximo
            erro = e
    raise erro


def _tocar(audio: bytes, parar: threading.Event):
    import sounddevice as sd

    with wave.open(io.BytesIO(audio)) as w:
        with sd.RawOutputStream(samplerate=w.getframerate(), channels=w.getnchannels(), dtype="int16") as saida:
            while not parar.is_set() and (pedaco := w.readframes(w.getframerate() // 10)):
                saida.write(pedaco)


class VozNatural(QObject):
    """Mesma interface de VozSaida."""
    terminou = Signal()
    _falhou = Signal(str, object)

    def __init__(self, config, reserva, sintetizar=_sintetizar, tocar=_tocar):
        super().__init__()
        self.config, self.reserva = config, reserva
        self._sintetizar, self._tocar = sintetizar, tocar
        self._parar = threading.Event()
        self._tocando = self._preparando = None
        reserva.terminou.connect(self.terminou)
        self._falhou.connect(self._usar_reserva)

    @property
    def disponivel(self) -> bool:
        return bool(self.config.chave_gemini.strip()) or self.reserva.disponivel

    def nomes(self) -> list[str]:
        return self.reserva.nomes()

    def usar(self, preferida: str):
        self.reserva.usar(preferida)

    @property
    def falando(self) -> bool:
        tocando = self._tocando is not None and not self._tocando.is_set()
        return tocando or getattr(self.reserva, "falando", False)

    @property
    def preparando(self) -> bool:
        return self._preparando is not None and not self._preparando.is_set()

    def falar(self, texto: str):
        self.parar()
        chave = self.config.chave_gemini.strip()
        if not chave or not texto:
            self.reserva.falar(texto)
            return
        parar = self._parar = threading.Event()
        voz = self.config.voz_natural
        self._preparando = parar

        def tarefa():
            try:
                audio = self._sintetizar(texto, voz, chave)
                if parar.is_set():
                    return
                self._preparando, self._tocando = None, parar
                self._tocar(audio, parar)
                self._tocando = None
                if not parar.is_set():
                    self.terminou.emit()
            except Exception:
                self._preparando = self._tocando = None
                self._falhou.emit(texto, parar)

        threading.Thread(target=tarefa, daemon=True).start()

    def _usar_reserva(self, texto: str, parar: threading.Event):
        if not parar.is_set():
            self.reserva.falar(texto)

    def parar(self):
        self._parar.set()
        self.reserva.parar()

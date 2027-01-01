"""Voz natural (Gemini) para as respostas do modo de texto, com a do Windows de reserva."""
import base64
import array
import io
import logging
import threading
import time
import wave

from PySide6.QtCore import QObject, Signal

from .. import registro

MODELOS = ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts")
VOZES = ["Puck", "Kore", "Charon", "Aoede", "Fenrir", "Leda", "Orus", "Zephyr", "Sulafat", "Achird"]


_sem_cota: dict[str, float] = {}  # modelo -> quando vale a pena tentar de novo
_ESPERA_COTA_S = 3600


def _sintetizar(texto: str, voz: str, chave: str, criar=None) -> bytes:
    if criar is None:
        from google import genai

        criar = genai.Client
    # sem novas tentativas: a biblioteca esperaria as horas que o Google pedir, com o Simão mudo
    cliente = criar(api_key=chave, http_options={"api_version": "v1beta", "timeout": 30000,
                                                 "retry_options": {"attempts": 1}})
    erro = RuntimeError("sem cota para a voz natural")
    for modelo in MODELOS:
        if time.monotonic() < _sem_cota.get(modelo, 0):
            continue
        try:
            r = cliente.interactions.create(
                model=modelo,
                input=[{"type": "user_input", "content": [{"type": "text", "text": texto}]}],
                response_format={"type": "audio"},
                generation_config={"speech_config": [{"voice": voz}]})
            return base64.b64decode(r.output_audio.data)
        except Exception as e:  # cota ou modelo fora do ar: tenta o próximo
            erro = e
            if getattr(e, "status_code", None) == 429:
                _sem_cota[modelo] = time.monotonic() + _ESPERA_COTA_S
    raise erro


def _prazo(texto: str) -> float:
    """Quanto esperar pela voz natural antes de usar a do Windows; texto longo demora mais."""
    return min(10 + len(texto) / 40, 30)


def _volume(pedaco: bytes) -> float:
    amostras = array.array("h", pedaco[:len(pedaco) // 2 * 2])
    return (sum(a * a for a in amostras) / max(len(amostras), 1)) ** 0.5 / 32768


def _tocar(audio: bytes, parar: threading.Event):
    import sounddevice as sd

    with wave.open(io.BytesIO(audio)) as w:
        with sd.RawOutputStream(samplerate=w.getframerate(), channels=w.getnchannels(), dtype="int16") as saida:
            while not parar.is_set() and (pedaco := w.readframes(w.getframerate() // 10)):
                parar.nivel = _volume(pedaco)  # o que está saindo agora, para os olhos
                saida.write(pedaco)


class VozNatural(QObject):
    """Mesma interface de VozSaida."""
    terminou = Signal()
    _falhou = Signal(str, object)

    def __init__(self, config, reserva, sintetizar=_sintetizar, tocar=_tocar, prazo=_prazo):
        super().__init__()
        self.config, self.reserva = config, reserva
        self._sintetizar, self._tocar, self._prazo = sintetizar, tocar, prazo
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
    def nivel(self) -> float:
        """Volume do que toca. A voz do Windows não informa: fica em zero."""
        tocando = self._tocando
        return getattr(tocando, "nivel", 0.0) if tocando is not None and not tocando.is_set() else 0.0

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

        trava, dono = threading.Lock(), []

        def assumir() -> bool:  # ou o áudio chega a tempo, ou a reserva fala; nunca os dois
            with trava:
                if dono or parar.is_set():
                    return False
                dono.append(True)
                return True

        def desistir():
            if assumir():
                self._preparando = None
                self._falhou.emit(texto, parar)

        limite = threading.Timer(self._prazo(texto), desistir)
        limite.daemon = True

        def tarefa():
            try:
                audio = self._sintetizar(texto, voz, chave)
                if not assumir():
                    return
                limite.cancel()
                self._preparando, self._tocando = None, parar
                self._tocar(audio, parar)
                self._tocando = None
                if not parar.is_set():
                    self.terminou.emit()
            except Exception as erro:
                logging.getLogger(__name__).warning("voz natural indisponível: %s", registro.resumo(erro))
                if not dono and not assumir():
                    return
                limite.cancel()
                self._preparando = self._tocando = None
                self._falhou.emit(texto, parar)

        limite.start()
        threading.Thread(target=tarefa, daemon=True).start()

    def _usar_reserva(self, texto: str, parar: threading.Event):
        if not parar.is_set():
            self.reserva.falar(texto)

    def parar(self):
        self._parar.set()
        self.reserva.parar()

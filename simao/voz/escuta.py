"""Microfone e transcrição, tudo no próprio computador."""
import queue
import re
import threading

import numpy as np
from PySide6.QtCore import QObject, Signal

from ..configuracao import pasta_dados

TAXA = 16000
_CHAMADO = re.compile(r"^\s*sim[ãa]o\b[\s,!.?:;-]*(.*)$", re.IGNORECASE | re.DOTALL)
_SAUDA = re.compile(r"^\s*(ol[áa]|oi|ei)[,!]?\s+sim[ãa]o\b", re.IGNORECASE)


def separar_chamado(texto: str) -> str | None:
    """None se a frase não chama o Simão; senão, o pedido (pode ser vazio)."""
    if _SAUDA.match(texto):
        return texto.strip()
    achado = _CHAMADO.match(texto)
    return achado.group(1).strip() if achado else None


def cortar_silencio(blocos, limiar=0.01, silencio_s=1.2, maximo_s=30, espera_s=8) -> np.ndarray:
    """Junta blocos de áudio do começo da fala até um silêncio. Vazio se ninguém falar."""
    antes, fala = [], []
    total = esperou = quieto = 0.0
    for bloco in blocos:
        duracao = len(bloco) / TAXA
        alto = float(np.sqrt(np.mean(np.square(bloco)))) >= limiar
        if not fala:
            if not alto:
                antes = (antes + [bloco])[-3:]
                esperou += duracao
                if esperou >= espera_s:
                    break
                continue
            fala = list(antes)
            total = sum(len(b) for b in fala) / TAXA
        if total + duracao > maximo_s + 1e-9:
            break
        fala.append(bloco)
        total += duracao
        quieto = 0.0 if alto else quieto + duracao
        if quieto >= silencio_s - 1e-9:
            break
    return np.concatenate(fala) if fala else np.zeros(0, dtype=np.float32)


def _microfone(parar: threading.Event):
    import sounddevice as sd

    with sd.InputStream(samplerate=TAXA, channels=1, dtype="float32", blocksize=TAXA // 10) as entrada:
        while not parar.is_set():
            bloco, _ = entrada.read(TAXA // 10)
            yield bloco[:, 0].copy()


class Transcritor:
    def __init__(self, avisar=lambda texto: None):
        self._modelo, self._avisar = None, avisar

    def __call__(self, audio: np.ndarray) -> str:
        if self._modelo is None:
            from faster_whisper import WhisperModel

            self._avisar("preparando a voz (na primeira vez demora)...")
            self._modelo = WhisperModel("small", device="cpu", compute_type="int8",
                                        download_root=str(pasta_dados() / "modelos"))
        trechos, _ = self._modelo.transcribe(audio, language="pt", hotwords="Simão", vad_filter=True)
        return " ".join(t.text.strip() for t in trechos).strip()


class Escuta(QObject):
    """Uma única thread usa o microfone: pedido pelo botão ou espera pelo chamado."""
    ouviu = Signal(str)
    erro = Signal(str)
    estado = Signal(str)

    def __init__(self, transcrever=None, microfone=_microfone):
        super().__init__()
        self._transcrever = transcrever or Transcritor(self.estado.emit)
        self._microfone = microfone
        self._pedidos = queue.Queue()
        self._parar = threading.Event()
        self._chamado = False
        self._pausado = False
        self._trava = threading.Lock()
        self._no_botao = False
        threading.Thread(target=self._rodar, daemon=True).start()

    @property
    def ouvindo_botao(self) -> bool:
        return self._no_botao or not self._pedidos.empty()

    def escutar(self):
        with self._trava:
            self._pedidos.put("botao")
            self._parar.set()

    def ligar_chamado(self, ligado: bool):
        self._chamado = ligado
        self._interromper_chamado()

    def pausar(self, pausado: bool):
        """Enquanto o Simão fala, o chamado não escuta (para ele não se ouvir)."""
        self._pausado = pausado
        if pausado:
            self._interromper_chamado()

    def _interromper_chamado(self):
        """Só o chamado é interrompido; a escuta pedida pelo botão continua."""
        with self._trava:
            if not self._no_botao:
                self._parar.set()

    def _rodar(self):
        while True:
            try:
                self._pedidos.get(timeout=0.2)
                botao = True
            except queue.Empty:
                botao = False
                if not self._chamado or self._pausado:
                    continue
            with self._trava:
                if not botao and not self._pedidos.empty():
                    continue  # o botão chegou agora; ele tem prioridade
                self._parar.clear()
                self._no_botao = botao
            try:
                self._uma_vez(botao)
            except Exception:
                self._chamado = False
                self.erro.emit("Não consegui usar o microfone ou o reconhecimento de voz. "
                               "Você ainda pode escrever.")
            finally:
                with self._trava:
                    self._no_botao = False

    def _uma_vez(self, botao: bool):
        self.estado.emit("ouvindo você..." if botao else 'microfone aberto: diga "Simão"')
        audio = cortar_silencio(self._microfone(self._parar), espera_s=8 if botao else 3600)
        if self._parar.is_set():
            self.estado.emit("pronto")
            return
        if not len(audio):
            self.estado.emit("pronto")
            return
        if botao:
            self.estado.emit("entendendo...")
        texto = self._transcrever(audio)
        if not botao:
            texto = separar_chamado(texto)
            if texto is None or self._parar.is_set():
                return
        elif not texto:
            self.erro.emit("Não entendi. Pode repetir?")
            return
        self.estado.emit("pronto")
        self.ouviu.emit(texto)

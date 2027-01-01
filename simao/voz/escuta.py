"""Microfone e transcrição, tudo no próprio computador."""
import logging
import queue
import re
import threading

import numpy as np
from PySide6.QtCore import QObject, Signal

from ..configuracao import pasta_modelos
from ..falhas import mensagem_da_escuta

TAXA = 16000
# o reconhecedor nem sempre escreve "Simão" do mesmo jeito
_NOME = r"(?:sim[ãa][ou]|simon|symon|chim[ãa]o|cim[ãa]o|sim,\s*n[ãa]o)(?!\w)"
_CHAMADO = re.compile(rf"^\s*{_NOME}[\s,!.?:;-]*(.*)$", re.IGNORECASE | re.DOTALL)
_SAUDA = re.compile(rf"^\s*(ol[áa]|oi|ei|ô|opa|e a[íi]|fala|bom dia|boa tarde|boa noite)[,!]?\s+{_NOME}",
                    re.IGNORECASE)


def separar_chamado(texto: str) -> str | None:
    """None se a frase não chama o Simão; senão, o pedido (pode ser vazio)."""
    if _SAUDA.match(texto):
        return texto.strip()
    achado = _CHAMADO.match(texto)
    return achado.group(1).strip() if achado else None


def cortar_silencio(blocos, limiar=0.01, silencio_s=1.2, maximo_s=30, espera_s=8,
                    comecou=lambda: None) -> np.ndarray:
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
            comecou()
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
    def __init__(self, avisar=lambda texto: None, modelo="small", lista=lambda: ["Simão"]):
        self._modelo, self._avisar, self._nome, self._lista = None, avisar, modelo, lista

    def __call__(self, audio: np.ndarray) -> str:
        if self._modelo is None:
            from faster_whisper import WhisperModel

            self._avisar("preparando a voz (na primeira vez demora)...")
            self._modelo = WhisperModel(self._nome, device="cpu", compute_type="int8",
                                        download_root=str(pasta_modelos()))
        trechos, _ = self._modelo.transcribe(audio, language="pt", hotwords=", ".join(self._lista()), vad_filter=True)
        return " ".join(t.text.strip() for t in trechos).strip()


class Escuta(QObject):
    """Uma única thread usa o microfone: pedido pelo botão ou espera pelo chamado."""
    ouviu = Signal(str)
    erro = Signal(str)
    estado = Signal(str)
    _ditado = Signal(object, str)  # quem pediu, o que foi ouvido (vazio se nada)

    def __init__(self, transcrever=None, microfone=_microfone, rapido=None,
                 lista=lambda: ["Simão"], envolver=lambda local: local):
        super().__init__()
        self._transcrever = transcrever or envolver(Transcritor(self.estado.emit, lista=lista))
        # o chamado precisa de resposta rápida
        self._rapido = rapido or transcrever or Transcritor(self.estado.emit, "base", lista)
        self.ouvindo = False  # há fala chegando agora
        self.pensando = False  # transcrevendo
        self.nivel = 0.0  # volume do microfone, para a animação
        self._microfone = microfone
        self._pedidos = queue.Queue()
        self._parar = threading.Event()
        self._chamado = False
        self._pausado = False
        self._trava = threading.Lock()
        self._no_botao = False
        self.permitido = lambda: True  # a política liga aqui: é o único lugar que abre o microfone
        self._receber = None  # ditado em andamento: o texto vai para quem pediu, não para a conversa
        self._ditado.connect(lambda receber, texto: receber(texto))
        threading.Thread(target=self._rodar, daemon=True).start()

    @property
    def ouvindo_botao(self) -> bool:
        return self._no_botao or not self._pedidos.empty()

    def escutar(self):
        with self._trava:
            self._pedidos.put("botao")
            self._parar.set()

    def ditar(self, receber):
        """Ouve uma fala e entrega o texto só a quem pediu; nunca vira pedido ao Simão."""
        with self._trava:
            self._pedidos.put(receber)
            self._parar.set()

    def cancelar(self):
        """Fecha o microfone agora, inclusive a escuta pedida pelo botão."""
        with self._trava:
            while not self._pedidos.empty():
                pedido = self._pedidos.get_nowait()
                if callable(pedido):
                    self._ditado.emit(pedido, "")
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
                pedido = self._pedidos.get(timeout=0.2)
                botao = True
                self._receber = pedido if callable(pedido) else None
            except queue.Empty:
                botao = False
                self._receber = None
                if not self._chamado or self._pausado:
                    continue
            with self._trava:
                if not botao and not self._pedidos.empty():
                    continue  # o botão chegou agora; ele tem prioridade
                self._parar.clear()
                self._no_botao = botao
            try:
                if not self.permitido():
                    self._chamado = False
                    if botao:
                        self.erro.emit("O microfone não está autorizado em Configurações, Permissões.")
                    continue
                self._uma_vez(botao)
            except Exception as erro:
                logging.getLogger(__name__).exception("falha na escuta")
                self._chamado = False
                self.erro.emit(mensagem_da_escuta(erro))
            finally:
                with self._trava:
                    self._no_botao = False
                self.ouvindo = self.pensando = False
                self._entregar("")  # quem ditou sempre recebe um desfecho

    def _entregar(self, texto: str):
        receber, self._receber = self._receber, None
        if receber:
            self._ditado.emit(receber, texto)

    def _uma_vez(self, botao: bool):
        self.estado.emit("ouvindo você..." if botao else 'diga "Simão"')
        self.ouvindo = botao

        def comecou():
            self.ouvindo = True

        def medindo(blocos):
            for bloco in blocos:
                self.nivel = float(np.sqrt(np.mean(np.square(bloco))))
                yield bloco

        audio = cortar_silencio(medindo(self._microfone(self._parar)), espera_s=8 if botao else 3600,
                                comecou=comecou)
        self.nivel = 0.0
        self.ouvindo = False
        if self._parar.is_set():
            self.estado.emit("pronto")
            return
        if not len(audio):
            self.estado.emit("pronto")
            return
        if botao:
            self.estado.emit("entendendo...")
        self.pensando = True
        texto = (self._transcrever if botao else self._rapido)(audio)
        self.pensando = False
        if self._receber:
            self.estado.emit("pronto")
            self._entregar(texto or "")
            return
        if not botao:
            ouvido, texto = texto, separar_chamado(texto)
            if texto is None and ouvido:
                self.estado.emit(f'ouvi "{ouvido[:40]}" (comece por "Simão")')
            if texto is None or self._parar.is_set():
                return
        elif not texto:
            self.erro.emit("Não entendi. Pode repetir?")
            return
        self.estado.emit("pronto")
        self.ouviu.emit(texto)

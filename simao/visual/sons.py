"""Sons próprios, sintetizados aqui (nenhum arquivo de terceiros). Curtos e baixos."""
import logging

import numpy as np

log = logging.getLogger("simao.visual")

TAXA = 24000
# nome: (rótulo, notas em (hertz, segundos))
SONS = {
    "inicio": ("Ao iniciar", ((220, 0.12), (330, 0.12), (440, 0.22))),
    "escuta_inicio": ("Começo da escuta", ((660, 0.07),)),
    "escuta_fim": ("Fim da escuta", ((440, 0.07),)),
    "autorizacao": ("Pedido de autorização", ((523, 0.10), (0, 0.06), (523, 0.10))),
    "conclusao": ("Tarefa concluída", ((440, 0.09), (660, 0.16))),
    "falha": ("Falha", ((220, 0.14), (165, 0.22))),
    "notificacao": ("Aviso importante", ((587, 0.12), (784, 0.14))),
    "fim": ("Ao encerrar", ((330, 0.10), (220, 0.18))),
}


def gerar(nome: str, volume: float) -> np.ndarray:
    partes = []
    for hertz, segundos in SONS[nome][1]:
        t = np.arange(int(TAXA * segundos)) / TAXA
        onda = np.sin(2 * np.pi * hertz * t) + 0.25 * np.sin(4 * np.pi * hertz * t)
        subida = np.minimum(1.0, t / 0.008)  # sem estalo no começo nem no fim
        partes.append(onda * subida * np.exp(-t * 3 / segundos))
    return (np.concatenate(partes) * 0.4 * volume).astype(np.float32)


def _saida(dados: np.ndarray, taxa: int):
    import sounddevice as sd

    sd.play(dados, taxa)


class Tocador:
    def __init__(self, tocar=_saida):
        self._tocar = tocar

    def tocar(self, nome: str, prefs, ocupado: bool = False):
        """`ocupado`: conversa ao vivo ou jogo na tela; aí não se faz barulho."""
        if ocupado or not prefs.sons or prefs.volume <= 0 or nome in prefs.sons_desligados:
            return
        try:
            self._tocar(gerar(nome, prefs.volume), TAXA)
        except Exception as erro:  # noqa: BLE001 - enfeite não derruba o programa
            log.warning("som %s não tocou: %s", nome, type(erro).__name__)

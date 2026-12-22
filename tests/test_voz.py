import numpy as np
from PySide6.QtCore import QObject, Signal

from simao.voz.escuta import TAXA, cortar_silencio
from simao.voz.fala import VozSaida, escolher_voz

BLOCO = TAXA // 10  # 0,1 s
MUDO = np.zeros(BLOCO, dtype=np.float32)
SOM = np.full(BLOCO, 0.2, dtype=np.float32)


def segundos(audio):
    return len(audio) / TAXA


def test_para_depois_do_silencio():
    blocos = iter([MUDO] * 5 + [SOM] * 10 + [MUDO] * 100)
    audio = cortar_silencio(blocos)
    assert 2.2 <= segundos(audio) <= 2.6  # 1 s de fala + 1,2 s de silêncio + pequena folga antes
    assert len(list(blocos)) > 0


def test_respeita_o_maximo():
    assert segundos(cortar_silencio([SOM] * 1000, maximo_s=3)) <= 3.0


def test_so_silencio_volta_vazio():
    assert len(cortar_silencio([MUDO] * 200, espera_s=2)) == 0


def test_escolhe_a_voz_pedida_ou_a_primeira():
    nomes = ["Microsoft Maria", "Microsoft Daniel"]
    assert escolher_voz(nomes, "Microsoft Daniel") == 1
    assert escolher_voz(nomes, "outra") == 0


def test_botao_interrompe_antes_de_escutar(app):
    from simao.voz.controle import ControleVoz

    ordem = []

    class Saida(QObject):
        terminou = Signal()

        def parar(self):
            ordem.append("parar")

        def falar(self, t):
            ordem.append("falar")

    class Ouvido(QObject):
        ouviu = Signal(str)
        erro = Signal(str)
        estado = Signal(str)

        def escutar(self):
            ordem.append("escutar")

        def pausar(self, p):
            pass

        def ligar_chamado(self, l):
            pass

    ControleVoz(Saida(), Ouvido()).apertar_botao()
    assert ordem == ["parar", "escutar"]


def test_fim_da_fala_nao_cancela_a_escuta_do_botao(app):
    import time

    from simao.voz.escuta import Escuta

    def microfone(parar):
        for bloco in [SOM] * 10 + [MUDO] * 20:
            if parar.is_set():
                return
            time.sleep(0.01)
            yield bloco

    escuta = Escuta(transcrever=lambda audio: "que horas são", microfone=microfone)
    ouvido = []
    escuta.ouviu.connect(ouvido.append)
    escuta.escutar()
    time.sleep(0.05)
    escuta.pausar(False)  # chega atrasado, depois de interromper a fala
    escuta.ligar_chamado(False)
    fim = time.time() + 3
    while not ouvido and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    assert ouvido == ["que horas são"]

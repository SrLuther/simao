import time

import pytest

from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.aro import CORES_ARO
from simao.ui.janela import JanelaPrincipal
from simao.voz.controle import ControleVoz
from simao.voz.escuta import Escuta, separar_chamado
from tests.test_janela import ConversaFalsa
from tests.test_voz import MUDO, SOM


@pytest.mark.parametrize("texto,esperado", [
    ("Simon, que horas são?", "que horas são?"), ("Sim, não, abra a pasta", "abra a pasta"),
    ("Simau!", ""), ("Bom dia, Simão", "Bom dia, Simão"), ("Ô Simão, tudo bem?", "Ô Simão, tudo bem?"),
    ("o Simão é legal", None), ("sim, eu quero", None), ("Simples assim", None)])
def test_chamado_tolera_o_reconhecedor(texto, esperado):
    assert separar_chamado(texto) == esperado


def test_apertar_o_botao_nao_deixa_o_chamado_pausado(app):
    from PySide6.QtCore import QObject, Signal

    pausas = []

    class Saida(QObject):
        terminou = Signal()

        def parar(self):
            pass

        def falar(self, t):
            pass

    class Ouvido(QObject):
        ouviu = Signal(str)
        erro = Signal(str)
        estado = Signal(str)
        ouvindo_botao = False

        def pausar(self, p):
            pausas.append(p)

        def escutar(self):
            pass

    c = ControleVoz(Saida(), Ouvido())
    c.falar("oi")
    c.apertar_botao()
    assert pausas == [True, False]


def test_escuta_usa_o_reconhecedor_rapido_no_chamado_e_marca_que_ouve(app):
    usados, vistos = [], []

    def microfone(parar):
        for bloco in [SOM] * 8 + [MUDO] * 20:
            if parar.is_set():
                return
            vistos.append(escuta.ouvindo)
            time.sleep(0.01)
            yield bloco

    escuta = Escuta(transcrever=lambda a: usados.append("forte") or "x",
                    microfone=microfone, rapido=lambda a: usados.append("rapido") or "Simão, oi")
    ouvido = []
    escuta.ouviu.connect(ouvido.append)
    escuta.ligar_chamado(True)
    fim = time.time() + 3
    while not ouvido and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    escuta.ligar_chamado(False)
    assert ouvido[0] == "oi" and usados[0] == "rapido"
    assert vistos[0] is False and True in vistos  # azul só quando há fala


def test_cores_do_aro(app, tmp_path):
    assert CORES_ARO == {"ouvindo": "#2f80ff", "falando": "#22c55e", "pensando": "#facc15",
                         "repouso": "#f97316", "botao": "#ef4444",
                         "mudo": "#9ca3af"}
    config = Config()
    janela = JanelaPrincipal(ConversaFalsa(), config, Memoria(tmp_path))
    assert janela.situacao() == "botao"
    config.chamado_ligado = True
    assert janela.situacao() == "repouso"
    janela.ocupado = True
    assert janela.situacao() == "pensando"
    janela.atualizar_aro()
    assert janela.aro.situacao == "pensando"

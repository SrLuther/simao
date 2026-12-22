import asyncio

from PySide6.QtCore import QObject, Signal

from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.aro import CORES_ARO
from simao.ui.janela import JanelaPrincipal
from simao.voz.controle import ControleVoz
from simao.voz.vivo import ConversaViva
from tests.test_janela import ConversaFalsa
from tests.test_vivo import ferramentas, msg

VOZ = b"\x10\x20" * 800


def viva_de(tmp_path, **cfg):
    f, *_ = ferramentas(tmp_path)
    return ConversaViva(Config(chave_gemini="x", **cfg), f)


def test_nao_manda_o_microfone_enquanto_fala(app, tmp_path):
    viva = viva_de(tmp_path)
    assert viva.filtrar(VOZ, agora=10.0) == VOZ
    viva.alto.tocar(b"\x01" * 4000)
    assert viva.filtrar(VOZ, agora=20.0) == bytes(len(VOZ))
    viva.alto.limpar()
    assert viva.filtrar(VOZ, agora=20.3) == bytes(len(VOZ))  # o eco ainda está no ar
    assert viva.filtrar(VOZ, agora=21.0) == VOZ
    viva.pensando = True
    assert viva.filtrar(VOZ, agora=30.0) == bytes(len(VOZ))


def test_com_fone_da_para_interromper_falando(app, tmp_path):
    viva = viva_de(tmp_path, interromper_falando=True)
    viva.alto.tocar(b"\x01" * 4000)
    assert viva.filtrar(VOZ, agora=1.0) == VOZ
    viva.mudo = True
    assert viva.filtrar(VOZ, agora=1.0) == bytes(len(VOZ))


def test_interromper_descarta_o_resto_da_resposta(app, tmp_path):
    viva = viva_de(tmp_path)

    def audio():
        m = msg()
        m.data = b"\x01" * 100
        return m

    async def rodar():
        await viva._tratar(None, audio())
        viva.interromper()
        await viva._tratar(None, audio())
        assert not viva.alto.tocando
        await viva._tratar(None, msg(turn_complete=True))
        await viva._tratar(None, audio())
        assert viva.alto.tocando

    asyncio.run(rodar())


class Saida(QObject):
    terminou = Signal()
    falando = preparando = False

    def parar(self):
        self.terminou.emit()

    def falar(self, t):
        self.parar()
        self.preparando = True


class Ouvido(QObject):
    ouviu = Signal(str)
    erro = Signal(str)
    estado = Signal(str)
    ouvindo_botao = False

    def __init__(self):
        super().__init__()
        self.pausado, self.chamado, self.cancelado = False, None, 0

    def pausar(self, p):
        self.pausado = p

    def ligar_chamado(self, l):
        self.chamado = l

    def cancelar(self):
        self.cancelado += 1

    def escutar(self):
        pass


def test_escuta_continua_fechada_enquanto_prepara_a_voz(app):
    saida, ouvido = Saida(), Ouvido()
    controle = ControleVoz(saida, ouvido)  # precisa continuar vivo para receber o sinal
    controle.falar("resposta")
    assert ouvido.pausado
    saida.preparando = False
    saida.terminou.emit()
    assert not ouvido.pausado


def test_botao_silenciar(app, tmp_path):
    config = Config(chamado_ligado=True)
    janela = JanelaPrincipal(ConversaFalsa(), config, Memoria(tmp_path))
    ouvido = Ouvido()
    janela.por_voz(ControleVoz(Saida(), ouvido))
    janela.botao_silenciar.click()
    assert janela.mudo and ouvido.chamado is False and ouvido.cancelado == 1
    assert janela.situacao() == "mudo" and "mudo" in CORES_ARO
    janela.botao_silenciar.click()
    assert not janela.mudo and ouvido.chamado is True
    janela.botao_silenciar.click()
    janela.botao_falar.click()  # pedir para falar reabre o microfone
    assert not janela.mudo

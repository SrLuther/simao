import threading

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from simao import remoto
from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.configuracoes import DialogoConfiguracoes
from simao.ui.janela import JanelaPrincipal
from tests.test_janela import ConversaFalsa, esperar

ENDERECO = "https://meu-pc.rede.ts.net:7443"


class Remoto:
    def __init__(self, ligado=False, instalado=True):
        self.ligado, self.instalado, self.consultas = ligado, instalado, 0
        self.confirmar = lambda: False

    def ativo(self):
        return self.ligado

    def consultar(self):
        self.consultas += 1
        return remoto.Estado(self.ligado, ENDERECO if self.ligado else "")

    def localizar(self):
        return "TailRemote.exe" if self.instalado else None


def nova(app, tmp_path, falso):
    janela = JanelaPrincipal(ConversaFalsa(), Config(), Memoria(tmp_path))
    janela.por_remoto(falso)
    return janela


def test_aviso_acompanha_o_estado_real(app, tmp_path):
    falso = Remoto(ligado=True)  # ligado por fora do Simão
    janela = nova(app, tmp_path, falso)
    aviso = janela.acesso.aviso
    esperar(app, lambda: ENDERECO in aviso.text())
    assert not aviso.isHidden() and "ACESSO REMOTO LIGADO" in aviso.text()
    falso.ligado = False
    esperar(app, lambda: janela.acesso.verificar() or aviso.isHidden())


def test_aviso_de_rede_local(app, tmp_path):
    janela = nova(app, tmp_path, Remoto())
    janela.acesso.mostrar(remoto.Estado(True, rede_local=True))
    assert "REDE LOCAL" in janela.acesso.aviso.text()


def test_a_caixa_comeca_em_nao(app, tmp_path):
    janela = nova(app, tmp_path, Remoto())
    caixa = janela.acesso.caixa()
    nao = caixa.button(QMessageBox.No)
    assert caixa.defaultButton() is nao and caixa.escapeButton() is nao
    assert nao.text() == "Não" and "controle total" in caixa.text()


def _responder_a_caixa(botao):
    def clicar():
        caixa = QApplication.activeModalWidget()
        if caixa is None:
            QTimer.singleShot(10, clicar)
        else:
            caixa.button(botao).click()

    QTimer.singleShot(0, clicar)


def test_so_o_clique_em_sim_confirma(app, tmp_path):
    falso = Remoto()
    nova(app, tmp_path, falso)
    for botao, esperado in ((QMessageBox.Yes, True), (QMessageBox.No, False)):
        respostas = []
        _responder_a_caixa(botao)
        fio = threading.Thread(target=lambda: respostas.append(falso.confirmar()))  # como a conversa chama
        fio.start()
        esperar(app, lambda: respostas)
        fio.join()
        assert respostas == [esperado]


def test_sem_resposta_vale_nao(app, tmp_path):
    janela = nova(app, tmp_path, Remoto())
    janela.acesso.limite_ms = 50
    assert janela.acesso.confirmar() is False


def test_configuracoes_mostram_o_acesso_remoto(app, tmp_path):
    for instalado in (True, False):
        dialogo = DialogoConfiguracoes(Config(), Memoria(tmp_path), remoto=Remoto(instalado=instalado))
        assert ("não instalado" in dialogo.estado_remoto.text()) is not instalado
        assert dialogo.instalar_remoto.isHidden() is instalado


def test_instalar_pede_para_confirmar_com_o_aviso(app, tmp_path, monkeypatch):
    avisos = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: avisos.append(a) or QMessageBox.No)
    monkeypatch.setattr(remoto, "baixar_instalador", lambda pasta: avisos.append("baixou"))
    dialogo = DialogoConfiguracoes(Config(), Memoria(tmp_path), remoto=Remoto(instalado=False))
    dialogo.instalar_remoto.click()
    assert len(avisos) == 1 and "CONTROLE TOTAL" in avisos[0][2] and avisos[0][4] == QMessageBox.No


def test_nao_instala_sem_o_tailscale(app, tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: QMessageBox.Yes)
    baixados = []
    monkeypatch.setattr(remoto, "baixar_instalador", baixados.append)
    falso = Remoto(instalado=False)
    falso.problema_tailscale = lambda certificados=True: "Instale o Tailscale antes."
    dialogo = DialogoConfiguracoes(Config(), Memoria(tmp_path), remoto=falso)
    dialogo.instalar_remoto.click()
    esperar(app, lambda: "Instale o Tailscale" in dialogo.estado_remoto.text())
    assert not baixados

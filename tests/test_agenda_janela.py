from datetime import datetime
from types import SimpleNamespace as NS

import pytest
from PySide6.QtWidgets import QMessageBox, QPushButton, QWidget

from simao.agenda import Agenda
from simao.configuracao import Config
from simao.google_agenda import ErroGoogle
from simao.memoria import Memoria
from simao.ui.agenda import DialogoGoogle, PainelAgenda
from simao.ui.configuracoes import DialogoConfiguracoes
from simao.ui.janela import JanelaPrincipal
from tests.test_agenda import Relogio
from tests.test_agenda_google import AMANHA, GoogleFalso
from tests.test_janela import ConversaFalsa, esperar


class Voz:
    def __init__(self):
        self.ditas = []
        self.saida = NS(falando=False, preparando=False)
        self.escuta = NS(ouvindo=False, pensando=False, ouvindo_botao=False)

    def falar(self, texto):
        self.ditas.append(texto)


def montar(app, tmp_path, google=None):
    relogio = Relogio()
    agenda = Agenda(tmp_path, agora=relogio, google=google)
    janela = JanelaPrincipal(ConversaFalsa(), Config(), Memoria(tmp_path))
    janela.voz = Voz()
    return janela, agenda, relogio


def lembretes(janela):
    return janela.historico.toPlainText().count("Lembrete")


def test_botao_agenda_na_lateral(app, tmp_path):
    janela, agenda, _ = montar(app, tmp_path)
    janela.por_agenda(agenda)
    assert any(b.text() == "Agenda" for b in janela.findChildren(QPushButton))


def test_lembrete_escrito_e_falado_uma_vez(app, tmp_path):
    janela, agenda, relogio = montar(app, tmp_path)
    agenda.marcar("tomar o remédio", "2026-12-22T11:00")
    janela.por_agenda(agenda)
    janela.ver_agenda()
    assert lembretes(janela) == 0
    relogio.agora = datetime(2026, 12, 22, 11, 0)
    janela.ver_agenda()
    janela.ver_agenda()
    assert lembretes(janela) == 1 and janela.voz.ditas == ["Lembrete: tomar o remédio."]


def test_ocupado_ouvindo_ou_ao_vivo_mostra_sem_falar(app, tmp_path):
    janela, agenda, relogio = montar(app, tmp_path)
    janela.por_agenda(agenda)
    for i, (objeto, campo) in enumerate(((janela, "ocupado"), (janela.voz.escuta, "ouvindo"),
                                         (janela.voz.saida, "falando"), (janela, "viva"))):
        antes = len(janela.voz.ditas)
        agenda.marcar(f"item {i}", "2026-12-22T11:00")
        relogio.agora = datetime(2026, 12, 22, 11, 0)
        livre = getattr(objeto, campo)
        setattr(objeto, campo, NS(ativa=True) if campo == "viva" else True)
        janela.ver_agenda()
        assert lembretes(janela) == i + 1 and len(janela.voz.ditas) == antes
        setattr(objeto, campo, livre)
        janela.ver_agenda()  # agora pode falar
        assert f"item {i}" in janela.voz.ditas[-1] and len(janela.voz.ditas) == antes + 1
        relogio.agora = datetime(2026, 12, 22, 10, 0)


def test_problema_do_google_aparece_uma_vez(app, tmp_path):
    google = GoogleFalso()
    google.fora = True
    janela, agenda, _ = montar(app, tmp_path, google)
    avisos = []
    janela.sincronizou.connect(avisos.append)
    janela.por_agenda(agenda)
    esperar(app, lambda: avisos and not janela._sincronia.is_alive())  # ocupada, a segunda seria ignorada
    janela.sincronizar_agenda()
    esperar(app, lambda: len(avisos) == 2)
    assert janela.historico.toPlainText().count("Sem conexão") == 1


def test_painel_da_agenda_ve_e_apaga(app, tmp_path, monkeypatch):
    google = GoogleFalso()
    google.evento("g1", "reunião", AMANHA)
    agenda = Agenda(tmp_path, agora=Relogio(), google=google)
    agenda.marcar("dentista", "2026-12-24T09:00")
    dialogo = PainelAgenda(agenda)
    textos = [dialogo.lista.item(i).text() for i in range(dialogo.lista.count())]
    assert "reunião" in textos[0] and "(Google)" in textos[0] and "dentista" in textos[1]
    assert "(Google)" not in textos[1]
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.No)
    dialogo.lista.setCurrentRow(0)
    dialogo.apagar()
    assert len(agenda.listar()) == 2  # o do Google pede confirmação
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    dialogo.apagar()
    assert [c.texto for c in agenda.listar()] == ["dentista"]
    esperar(app, lambda: "g1" not in google.eventos)
    dialogo.lista.setCurrentRow(0)
    dialogo.apagar()
    assert agenda.listar() == [] and dialogo.lista.count() == 0 and not dialogo.vazia.isHidden()


class Conectavel(GoogleFalso):
    def __init__(self, erro=""):
        super().__init__()
        self.conectado, self.erro, self.recebido = False, erro, None

    def conectar(self, cliente, segredo, parar=None):
        if self.erro:
            raise ErroGoogle(self.erro)
        self.recebido, self.conectado = (cliente, segredo), True


def janela_do_google(tmp_path, google):
    return DialogoGoogle(Agenda(tmp_path, google=google))


def test_configuracoes_abrem_o_google_agenda(app, tmp_path, monkeypatch):
    abertas = []
    monkeypatch.setattr(DialogoGoogle, "exec", lambda self: abertas.append(self))
    d = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=lambda c: None,
                             agenda=Agenda(tmp_path, google=Conectavel()))
    [botao] = [b for b in d.findChildren(QPushButton) if "Google Agenda" in b.text()]
    botao.click()
    assert len(abertas) == 1


def test_conectar_e_desconectar_o_google(app, tmp_path):
    google = Conectavel()
    d = janela_do_google(tmp_path, google)
    assert d.google_botao.text() == "Conectar Google Agenda" and not d.google_id.isHidden()
    d.google_id.setText("id")
    d.google_segredo.setText("segredo")
    d.google_botao.click()
    esperar(app, lambda: d.google_botao.text() == "Desconectar Google Agenda")
    assert google.recebido == ("id", "segredo") and d.google_id.isHidden() and d.google_segredo.text() == ""
    d.google_botao.click()
    esperar(app, lambda: d.google_botao.text() == "Conectar Google Agenda")
    assert not google.conectado


def test_erro_ao_conectar_aparece(app, tmp_path):
    d = janela_do_google(tmp_path, Conectavel("Você não autorizou o acesso."))
    d.google_botao.click()
    esperar(app, lambda: "não autorizou" in d.google_estado.text() and d.google_botao.isEnabled())


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")
def test_falha_inesperada_na_sincronizacao_nao_cala_os_lembretes(app, tmp_path):
    google = GoogleFalso()
    janela, agenda, relogio = montar(app, tmp_path, google)
    agenda.marcar("remédio", "2026-12-22T11:00")
    agenda.sincronizar = lambda: 1 / 0
    janela.por_agenda(agenda)
    janela._sincronia.join(3)
    relogio.agora = datetime(2026, 12, 22, 11, 0)
    janela.ver_agenda()
    assert lembretes(janela) == 1


def com_painel(app, tmp_path):
    janela, agenda, relogio = montar(app, tmp_path)
    navegador = QWidget()
    navegador.abrir = lambda url: None
    janela.por_navegador(navegador)
    janela.por_agenda(agenda)
    return janela, agenda, navegador


def botao(janela, texto, marcavel=True):
    [achado] = [b for b in janela.findChildren(QPushButton) if b.text() == texto and b.isCheckable() == marcavel]
    return achado


def test_painel_troca_entre_navegador_e_agenda(app, tmp_path):
    janela, _, navegador = com_painel(app, tmp_path)
    assert janela.vistas.currentWidget() is navegador and botao(janela, "Navegador").isChecked()
    botao(janela, "Agenda").click()
    assert janela.vistas.currentWidget() is janela.painel_agenda and not botao(janela, "Navegador").isChecked()
    janela.mostrar_navegador()  # uma pesquisa ou um link traz o navegador de volta
    assert janela.vistas.currentWidget() is navegador and botao(janela, "Navegador").isChecked()


def test_botao_da_lateral_abre_a_agenda_no_painel_escondido(app, tmp_path):
    janela, *_ = com_painel(app, tmp_path)
    janela.alternar_navegador.click()
    assert janela.painel.isHidden()
    botao(janela, "Agenda", marcavel=False).click()
    assert not janela.painel.isHidden() and janela.vistas.currentWidget() is janela.painel_agenda
    janela.alternar_navegador.click()
    assert janela.painel.isHidden()


def test_agenda_do_painel_se_atualiza_sozinha(app, tmp_path):
    janela, agenda, _ = com_painel(app, tmp_path)
    botao(janela, "Agenda").click()
    agenda.marcar("dentista", "2026-12-24T09:00")
    janela.ver_agenda()
    assert "dentista" in janela.painel_agenda.lista.item(0).text()
    janela.painel_agenda.lista.setCurrentRow(0)
    janela.ver_agenda()  # sem mudança, a seleção fica
    assert janela.painel_agenda.lista.currentRow() == 0

"""Etapa 2B.1: a pergunta de autorização e a Central de permissões (janela fora da tela)."""
import threading
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

from simao import cancelamento
from simao.configuracao import Config
from simao.memoria import Memoria
from simao.nucleo import catalogo_padrao
from simao.nucleo.seguranca import CENTRAIS, Modo, Pedido, Resposta, Seguranca
from simao.ui.configuracoes import DialogoConfiguracoes
from simao.ui.permissoes import DialogoAutorizacao, DialogoPermissoes, PonteAutorizacao

PEDIDO = Pedido("ler_arquivos", "Ler arquivos e abrir pastas", "abrir_pasta", "Abrir uma pasta", "C:\\x<b>",
                "Abre a pasta.", "R2", "Vale para as subpastas.", tuple(Resposta))


def botoes(janela):
    return {b.text(): b for b in janela.findChildren(QPushButton)}


def pedir_de_outra_thread(app, ponte, evento=None, segundos=3.0):
    saida = []

    def rodar():
        cancelamento.usar(evento or threading.Event())
        try:
            saida.append(ponte.perguntar(PEDIDO))
        except cancelamento.Cancelada:
            saida.append("cancelada")

    t = threading.Thread(target=rodar, daemon=True)
    t.start()
    fim = time.monotonic() + segundos
    return t, saida, fim


def girar(app, ate, fim):
    while not ate() and time.monotonic() < fim:
        app.processEvents()
        time.sleep(0.01)


def test_pergunta_mostra_tudo_e_fechar_e_negar(app):
    janela = DialogoAutorizacao(PEDIDO)
    texto = janela.texto.text()
    for parte in ("Abrir uma pasta", "C:\\x<b>", "Abre a pasta.", "R2", "subpastas"):
        assert parte in texto
    assert janela.texto.textFormat() == Qt.PlainText  # o nome da pasta não vira formatação
    assert len(botoes(janela)) == 6
    janela.reject()
    assert janela.resposta == Resposta.NEGAR


def test_cada_botao_responde(app):
    for resposta in Resposta:
        janela = DialogoAutorizacao(PEDIDO)
        janela.botoes[resposta].click()
        assert janela.resposta == resposta


def test_quem_pede_de_outra_thread_recebe_o_clique(app):
    ponte = PonteAutorizacao()
    t, saida, fim = pedir_de_outra_thread(app, ponte)
    girar(app, lambda: ponte.janela is not None, fim)
    ponte.janela.botoes[Resposta.SESSAO].click()
    girar(app, lambda: not t.is_alive(), fim)
    assert saida == [Resposta.SESSAO] and ponte.janela is None


def test_cancelar_o_pedido_fecha_a_pergunta(app):
    ponte, evento = PonteAutorizacao(), threading.Event()
    t, saida, fim = pedir_de_outra_thread(app, ponte, evento)
    girar(app, lambda: ponte.janela is not None, fim)
    evento.set()
    girar(app, lambda: not t.is_alive() and ponte.janela is None, fim)
    assert saida == ["cancelada"] and ponte.janela is None


def test_sem_resposta_nega(app):
    ponte = PonteAutorizacao(prazo_s=0.1)
    t, saida, fim = pedir_de_outra_thread(app, ponte)
    girar(app, lambda: not t.is_alive() and ponte.janela is None, fim)
    assert saida == [Resposta.NEGAR]


def test_central_muda_revoga_e_restaura(app, tmp_path):
    s = Seguranca(tmp_path / "p.json", pastas_conhecidas=[])
    mudancas = []
    s.observar_mudanca(lambda: mudancas.append(1))
    central = DialogoPermissoes(s, catalogo_padrao())
    assert set(central.modos) == set(CENTRAIS)
    assert central.modos["microfone"].findData(Modo.PERGUNTAR.value) == -1
    central.modos["internet"].setCurrentIndex(central.modos["internet"].findData("negar"))
    assert s.modo("internet") == Modo.NEGAR and mudancas
    central.liberar_pasta(tmp_path, True)
    central.pastas.setCurrentRow(0)
    central.remover.click()
    assert s.regras_de_pasta() == []
    itens = [central.ferramentas.item(i) for i in range(central.ferramentas.count())]
    abrir = next(i for i in itens if i.data(Qt.UserRole) == "abrir_pasta")
    abrir.setCheckState(Qt.Unchecked)
    assert s.bloqueada("abrir_pasta")
    botoes(central)["Restaurar padrões"].click()
    assert s.modo("internet") == Modo.PERMITIR and not s.bloqueada("abrir_pasta")
    assert central.modos["internet"].currentData() == "permitir"


def test_central_mostra_o_historico(app, tmp_path):
    from tests.test_seguranca import abrir

    s = Seguranca(tmp_path / "p.json", pastas_conhecidas=[])
    abrir(s, tmp_path)
    central = DialogoPermissoes(s, catalogo_padrao())
    assert central.historico.count() >= 1 and "bloqueada" in central.historico.item(0).text()


def test_configuracoes_levam_a_central(app, tmp_path):
    janela = DialogoConfiguracoes(Config(), Memoria(tmp_path), seguranca=Seguranca())
    assert "Permissões e segurança" in botoes(janela)
    assert "Permissões e segurança" not in botoes(DialogoConfiguracoes(Config(), Memoria(tmp_path)))


def test_microfone_revogado_nao_abre(app):
    from simao.voz.escuta import Escuta

    abriu, erros = [], []

    def microfone(parar):
        abriu.append(1)
        yield from ()

    escuta = Escuta(transcrever=lambda a: "", microfone=microfone)
    escuta.permitido = lambda: False
    escuta.erro.connect(erros.append)
    escuta.ligar_chamado(True)
    escuta.escutar()
    girar(app, lambda: erros, time.monotonic() + 3)
    assert abriu == [] and "autorizado" in erros[0]


def test_microfone_revogado_nao_abre_a_conversa_ao_vivo(app):
    from simao.voz.vivo import ConversaViva, Ferramentas

    erros = []
    viva = ConversaViva(Config(chave_gemini="x"), Ferramentas(None))
    viva.permitido = lambda: False
    viva.erro.connect(erros.append)
    viva.iniciar()
    assert not viva.ativa and "autorizado" in erros[0]


def test_sem_microfone_a_janela_nao_manda_chamar(app, tmp_path):
    from simao.ui.janela import JanelaPrincipal

    class Voz:
        saida = None
        escuta = type("E", (), {"permitido": staticmethod(lambda: False), "ouvindo": False, "pensando": False})()

    janela = JanelaPrincipal(None, Config(chamado_ligado=True), Memoria(tmp_path))
    janela.voz = Voz()
    assert janela.situacao() == "mudo"  # e nada de convidar a chamar pelo nome

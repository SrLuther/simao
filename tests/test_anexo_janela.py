"""Etapa 2E: anexar e pedir resposta detalhada pela janela."""
from types import SimpleNamespace as NS

import pytest
from PySide6.QtWidgets import QFileDialog

from simao.configuracao import Config
from simao.conversa import Fala
from simao.memoria import Memoria
from simao.nucleo.seguranca import Modo
from simao.ui.janela import JanelaPrincipal


class Conversa:
    def __init__(self):
        self.pedidos = []

    def responder(self, texto, anexo=None, detalhado=False):
        self.pedidos.append((texto, anexo, detalhado))
        return Fala("longa resposta", falado="Respondi por escrito na tela.")


@pytest.fixture
def janela(app, tmp_path):
    j = JanelaPrincipal(Conversa(), Config(), Memoria(tmp_path))
    yield j
    j.close()


def enviar(app, j, texto):
    j.campo.setText(texto)
    j.botao_enviar.click()
    for _ in range(200):
        app.processEvents()
        if not j.ocupado:
            return
        __import__("time").sleep(0.01)


def test_anexo_escolhido_aparece_vai_junto_e_pode_ser_tirado(app, janela):
    assert janela.etiqueta_anexo.isHidden()
    anexo = NS(nome="nota.txt", tipo="texto", texto="x", imagem_png=None, aviso="")
    janela.anexou.emit(anexo)
    assert not janela.etiqueta_anexo.isHidden() and "nota.txt" in janela.etiqueta_anexo.text()
    assert "motor de IA" in janela.etiqueta_anexo.toolTip()
    enviar(app, janela, "resuma")
    enviar(app, janela, "e o total?")
    assert [p[1] for p in janela.conversa.pedidos] == [anexo, anexo]  # vale até tirar
    assert "nota.txt" in janela.historico.toPlainText()
    janela.etiqueta_anexo.click()
    enviar(app, janela, "oi")
    assert janela.conversa.pedidos[-1][1] is None and janela.etiqueta_anexo.isHidden()


def test_nome_longo_e_encurtado_e_os_controles_nao_alargam_a_janela(app, janela):
    antes = janela.minimumSizeHint().width()
    janela.anexou.emit(NS(nome="relatorio " * 20 + ".pdf", aviso=""))
    assert len(janela.etiqueta_anexo.text()) <= 40
    assert janela.minimumSizeHint().width() <= antes + 20


def test_resposta_detalhada_e_a_voz_nao_le_o_texto_todo(app, janela):
    falas = []
    janela.voz = NS(falar=falas.append, saida=NS(falando=False), escuta=NS(ouvindo=False, pensando=False))
    janela.detalhado.setChecked(True)
    enviar(app, janela, "explique")
    assert janela.conversa.pedidos[-1][2] is True
    assert falas == ["Respondi por escrito na tela."] and "longa resposta" in janela.historico.toPlainText()


def test_erro_ao_ler_o_arquivo_vira_recado(app, janela):
    janela.nao_anexou.emit("Não sei ler esse tipo de arquivo.")
    assert "Não sei ler" in janela.historico.toPlainText() and janela.etiqueta_anexo.isHidden()


def test_sem_permissao_de_ler_arquivos_nao_abre_a_escolha(app, janela, monkeypatch):
    from simao.ui import janela as modulo

    monkeypatch.setattr(modulo.QFileDialog, "getOpenFileName", lambda *a: pytest.fail("não podia perguntar"))
    janela.conversa.seguranca = NS(modo=lambda p: Modo.NEGAR)
    janela.botao_anexar.click()
    assert "Permissões" in janela.historico.toPlainText()


def test_criar_imagem_usa_o_que_esta_escrito_no_campo(app, janela):
    def responder(texto, criar_imagem=False):
        assert criar_imagem and texto == "um gato"
        return Fala("Pronto.", imagem=b"nao e imagem", falado="Criei a imagem.")

    janela.conversa.responder = responder
    janela.botao_imagem.click()  # campo vazio: nada acontece
    janela.campo.setText("um gato")
    janela.botao_imagem.click()
    for _ in range(200):
        app.processEvents()
        if not janela.ocupado:
            break
        __import__("time").sleep(0.01)
    assert "[imagem]" in janela.historico.toPlainText() and janela.campo.text() == ""


def test_anexar_no_modo_perguntar_abre_a_escolha_do_arquivo(app, janela, monkeypatch):
    """É o padrão de fábrica: escolher o arquivo na janela do Windows é a própria resposta."""
    abriu = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: abriu.append(1) or ("", ""))
    janela.conversa.seguranca = NS(modo=lambda p: Modo.PERGUNTAR, permitido=lambda p: False)
    janela.botao_anexar.click()
    assert abriu and "bloqueado" not in janela.historico.toPlainText()

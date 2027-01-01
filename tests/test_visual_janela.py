"""Etapa 2D: a janela mostra o que o programa está fazendo, nos três modos, e avisa com som."""
import threading
from types import SimpleNamespace as NS

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.janela import JanelaPrincipal
from simao.visual import sons
from simao.visual.preferencias import Visual


class Conversa:
    def responder(self, texto):
        raise AssertionError("o visual não pede nada à conversa")


@pytest.fixture
def janela(app, tmp_path):
    tocados = []
    j = JanelaPrincipal(Conversa(), Config(), Memoria(tmp_path))
    j.tocar_som = tocados.append
    j.tocados = tocados
    j.estados.evento("inicializando", -1, 0)
    yield j
    j.sair_do_imersivo()
    j.expandir()
    j.close()


def voz(**escuta):
    base = dict(ouvindo=False, pensando=False, nivel=0.0, ouvindo_botao=False, permitido=lambda: True,
                cancelar=lambda: None, ligar_chamado=lambda v: None)
    saida = NS(falando=False, preparando=False, nivel=0.0, parar=lambda: None)
    return NS(saida=saida, escuta=NS(**{**base, **escuta}), falar=lambda t: None)


def ver(j) -> str:
    j.atualizar_visual()
    return j.pantera.estado


def test_cada_fato_real_tem_seu_estado_e_texto(janela):
    j = janela
    assert ver(j) == "repouso" and j.situacao_texto.text() == "Aperte Falar"
    j.voz = voz()
    j.voz.escuta.ouvindo, j.voz.escuta.nivel = True, 0.2
    assert ver(j) == "ouvindo" and j.pantera.nivel == 0.2 and "Microfone aberto" in j.microfone.text()
    j.voz.escuta.ouvindo = False
    j.voz.saida.falando, j.voz.saida.nivel = True, 0.3
    assert ver(j) == "falando" and j.pantera.nivel == 0.3
    j.voz.saida.falando = False
    j.ocupado = True
    assert ver(j) == "processando" and j.situacao_texto.text() == "Pensando"
    j.conversa.ia = NS(raciocinando=1, sem_conexao=False)
    assert ver(j) == "raciocinando"
    j.tarefas = NS(rodando="T1", listar=lambda: [])
    assert ver(j) == "executando"
    j.autorizacao = NS(aguardando=True)
    assert ver(j) == "autorizacao"


def test_autorizacao_nao_esconde_o_aviso_de_microfone(janela):
    janela.voz = voz(ouvindo=True)
    janela.autorizacao = NS(aguardando=True)
    assert ver(janela) == "autorizacao" and "Microfone aberto" in janela.microfone.text()


def test_mudo_e_sem_permissao(janela):
    janela.voz = voz()
    janela.silenciar(True)
    assert ver(janela) == "mudo" and "desativado" in janela.microfone.text()
    janela.silenciar(False)
    janela.voz.escuta.permitido = lambda: False
    assert ver(janela) == "mudo"


def test_fim_de_tarefa_aparece_como_concluida_ou_falha(janela):
    tarefa = NS(id="T1", situacao=NS(value="concluida"))
    janela.tarefas = NS(rodando="T1", listar=lambda: [tarefa])
    ver(janela)
    janela.tarefas.rodando = ""
    assert ver(janela) == "concluido" and janela.tocados == ["conclusao"]
    janela.estados.evento("concluido", -1, 0)
    tarefa.situacao = NS(value="falhou")
    janela.tarefas.rodando = "T1"
    ver(janela)
    janela.tarefas.rodando = ""
    assert ver(janela) == "falha" and janela.tocados[-1] == "falha"


def test_resposta_com_falha_e_troca_de_provedor(janela):
    from simao.conversa import Fala

    janela._mostrar_fala(Fala("deu errado", falha=True))
    assert ver(janela) == "falha"
    janela.estados.evento("falha", -1, 0)
    janela.trocou_de_provedor("Alterei para o Gemini.")
    assert ver(janela) == "trocando" and "Alterei para o Gemini." in janela.historico.toPlainText()


def test_modo_compacto_mostra_o_estado_e_volta(janela, tmp_path):
    janela.arquivo_visual = tmp_path / "visual.json"
    janela.show()
    janela.compactar()
    assert janela.isHidden() and janela.compacto.isVisible()
    janela.ocupado = True
    ver(janela)
    assert janela.compacto.pantera.estado == "processando" and janela.compacto.estado.text() == "Pensando"
    janela.compacto.move(40, 50)
    janela.compacto.expandir.click()
    assert janela.isVisible() and not janela.compacto.isVisible()
    assert (janela.visual.compacto_x, janela.visual.compacto_y) == (40, 50)


def test_modo_imersivo_abre_e_sai_com_esc(app, janela):
    janela.show()
    janela.imergir()
    assert janela.imersivo.isVisible()
    janela.imersivo.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert not janela.imersivo.isVisible()


def test_modo_oled_escurece_parado_e_acende_na_atividade(janela):
    janela.visual.oled = True
    janela.aplicar_visual()
    assert "#000000" in janela.styleSheet()
    janela._parado_desde -= 500
    ver(janela)
    assert janela.pantera.fraco < 1 and janela.hora.isHidden()
    janela.ocupado = True
    ver(janela)
    assert janela.pantera.fraco == 1 and not janela.hora.isHidden()


def test_texto_maior_e_contraste(janela):
    janela.config.tema = "pantera"
    janela.aplicar_visual()
    normal = janela.styleSheet()
    janela.visual.escala_texto, janela.visual.contraste = 150, True
    janela.aplicar_visual()
    assert "font-size: 21px" in janela.styleSheet() and janela.styleSheet() != normal


def test_sons_respeitam_as_escolhas():
    feitos = []
    tocador = sons.Tocador(lambda dados, taxa: feitos.append((dados, taxa)))
    p = Visual()
    tocador.tocar("conclusao", p)
    assert len(feitos) == 1 and 0 < abs(feitos[0][0]).max() <= 0.5
    tocador.tocar("escuta_inicio", p)  # desligado de fábrica
    tocador.tocar("conclusao", p, ocupado=True)  # conversa ou jogo
    p.sons = False
    tocador.tocar("conclusao", p)
    p.sons, p.volume = True, 0.0
    tocador.tocar("conclusao", p)
    assert len(feitos) == 1
    assert set(sons.SONS) == {"inicio", "escuta_inicio", "escuta_fim", "autorizacao", "conclusao", "falha",
                              "notificacao", "fim"}


def test_som_quebrado_nao_derruba():
    def quebrar(*_):
        raise OSError("sem placa de som")

    sons.Tocador(quebrar).tocar("falha", Visual())


def test_aparencia_grava_previsualiza_e_restaura(app, tmp_path):
    from simao.ui.aparencia import DialogoAparencia

    p, mudou = Visual(), []
    d = DialogoAparencia(p, tmp_path / "visual.json", lambda: mudou.append(1), tocar=lambda n: mudou.append(n))
    d.perfil.setCurrentIndex(d.perfil.findData("economico"))
    d.intensidade.setValue(60)
    d.oled.setChecked(True)
    d.sons["falha"].setChecked(False)
    assert (p.perfil, p.intensidade, p.oled) == ("economico", 0.6, True) and "falha" in p.sons_desligados
    assert Visual.carregar(tmp_path / "visual.json") == p and mudou
    d.estado.setCurrentIndex(d.estado.findData("executando"))
    assert d.previa.estado == "executando"
    d.definir_cor("#123456")
    assert p.cores == {"executando": "#123456"}
    d.ouvir.click()
    assert mudou[-1] == "conclusao"
    d.restaurar.click()
    assert p == Visual()


def test_nivel_do_audio_que_toca(app):
    import io
    import wave

    import numpy as np

    from simao.voz import natural, vivo

    alto = vivo.Alto()
    alto.tocar((np.ones(2400, dtype=np.int16) * 8000).tobytes())
    alto.puxar(4800)
    assert 0.2 < alto.nivel < 0.3
    alto.puxar(4800)
    assert alto.nivel == 0

    arquivo, niveis = io.BytesIO(), []
    with wave.open(arquivo, "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", ""))
        w.writeframes((np.ones(4800, dtype=np.int16) * 8000).tobytes())
    parar = threading.Event()

    class Saida:
        def __init__(self, **_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def write(self, _):
            niveis.append(parar.nivel)

    import sys

    antes = sys.modules.get("sounddevice")
    sys.modules["sounddevice"] = NS(RawOutputStream=Saida)
    try:
        natural._tocar(arquivo.getvalue(), parar)
    finally:
        sys.modules["sounddevice"] = antes
    assert niveis and 0.2 < niveis[0] < 0.3


def test_overlay_usa_o_personagem_pequeno_e_acompanha_o_estado(app, tmp_path):
    from tests.test_overlay import montar

    c, *_ = montar(tmp_path)
    o = c.janela
    for texto, estado in (("Ouvindo", "ouvindo"), ("Traduzindo", "processando"), ("Falha", "falha"),
                          ("Concluído", "concluido"), ("Aguardando", "repouso")):
        o.estado.setText(texto)
        assert o.pantera.estado == estado and o.estado.text() == texto
    assert o.pantera.width() <= 56


def test_no_overlay_o_olho_muda_na_hora_e_sem_relogio(app, tmp_path):
    from tests.test_overlay import montar

    c, *_ = montar(tmp_path)
    c.mostrar()
    c.janela.estado.setText("Falha")
    assert c.janela.pantera.cor_olhos.name() == "#ef4444" and not c.janela.pantera.relogio.isActive()
    c.esconder()


def test_compacto_fora_de_todos_os_monitores_volta_para_a_tela(app, janela):
    from PySide6.QtGui import QGuiApplication

    janela.visual.compacto_x, janela.visual.compacto_y = 90000, 90000
    janela.compactar()
    assert QGuiApplication.primaryScreen().geometry().contains(janela.compacto.pos())


def test_os_controles_dos_modos_alcancam_pelo_teclado(janela):
    janela.compactar()
    janela.imergir()
    botoes = (janela.botao_compacto, janela.botao_imersivo, janela.botao_central, janela.compacto.falar,
              janela.compacto.conversar, janela.compacto.expandir, janela.imersivo.falar, janela.imersivo.sair)
    assert all(b.focusPolicy() & Qt.TabFocus for b in botoes)

"""Etapa 2B.3: overlay para jogos. Tela, teclado global e OCR simulados; janelas fora da tela."""
import json

import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage

from simao import atalhos, windows
from simao.nucleo.seguranca import CENTRAIS, Modo, Seguranca
from simao.ui.overlay import Controlador, Seletor
from simao.ui.overlay_config import LINKS, DialogoOverlay


# atalhos e ajustes

@pytest.mark.parametrize("texto, esperado", [("Ctrl+Alt+O", (3, ord("O"))), ("ctrl + shift + f9", (6, 0x78)),
                                             ("Alt+5", (1, ord("5")))])
def test_interpreta_o_atalho(texto, esperado):
    assert atalhos.interpretar(texto) == esperado


@pytest.mark.parametrize("texto", ["", "O", "Shift+O", "Ctrl+", "Ctrl+Alt+OO", "Ctrl+Banana", "Ctrl+A+B"])
def test_recusa_atalho_que_nao_vale(texto):
    with pytest.raises(ValueError):
        atalhos.interpretar(texto)


def test_padroes_nao_conflitam_entre_si_nem_com_o_de_falar():
    a = atalhos.Ajustes()
    assert atalhos.conflitos(a.atalhos) == {}
    assert set(a.atalhos) == set(atalhos.ACOES)


def test_conflito_repetido_reservado_e_invalido():
    teclas = atalhos.Ajustes().atalhos | {"selecionar": "Ctrl+Alt+O", "copiar": "Ctrl+Alt+S", "cliques": "x"}
    assert set(atalhos.conflitos(teclas)) == {"mostrar", "selecionar", "copiar", "cliques"}


def test_ajustes_gravados_e_arquivo_estragado(tmp_path):
    a = atalhos.Ajustes(opacidade=0.5, compacto=True, idioma="en-US")
    a.salvar(tmp_path / "overlay.json")
    lido = atalhos.Ajustes.carregar(tmp_path / "overlay.json")
    assert (lido.opacidade, lido.compacto, lido.idioma) == (0.5, True, "en-US")
    (tmp_path / "overlay.json").write_text("{lixo", encoding="utf-8")
    assert atalhos.Ajustes.carregar(tmp_path / "overlay.json") == atalhos.Ajustes()
    dados = {"opacidade": 7, "atalhos": {"mostrar": 3, "outra": "Ctrl+K"}, "largura": "x"}
    (tmp_path / "overlay.json").write_text(json.dumps(dados), encoding="utf-8")
    assert atalhos.Ajustes.carregar(tmp_path / "overlay.json") == atalhos.Ajustes(opacidade=1.0)


class User32:
    def __init__(self, ocupadas=()):
        self.ocupadas, self.registradas = set(ocupadas), {}

    def RegisterHotKey(self, janela, ident, mods, tecla):
        if tecla in self.ocupadas:
            return 0
        self.registradas[ident] = (mods, tecla)
        return 1

    def UnregisterHotKey(self, janela, ident):
        return self.registradas.pop(ident, None) is not None


class App:
    def installNativeEventFilter(self, filtro):
        self.filtro = filtro


def test_registra_varios_atalhos_e_diz_quais_estao_ocupados():
    user32, feitos = User32(ocupadas={ord("R")}), []
    teclas = windows.Atalhos(App(), user32)
    falhas = teclas.registrar({"mostrar": ("Ctrl+Alt+O", lambda: feitos.append("m")),
                               "selecionar": ("Ctrl+Alt+R", lambda: feitos.append("s"))})
    assert falhas == ["selecionar"] and len(user32.registradas) == 1
    teclas.disparar(next(iter(user32.registradas)))
    teclas.disparar(999)
    assert feitos == ["m"]
    assert teclas.registrar({"mostrar": ("Ctrl+Alt+P", lambda: None)}) == []
    assert list(user32.registradas.values()) == [(0x4003, ord("P"))]


# overlay

def figura(cor="white"):
    imagem = QImage(120, 40, QImage.Format_RGB32)
    imagem.fill(QColor(cor))
    return imagem


def montar(tmp_path, ler=lambda png, idioma: "bonjour", imagem=None, **extra):
    pedidos = []

    def capturar(area):
        pedidos.append(QRect(area))
        return imagem if imagem is not None else figura()

    s = Seguranca(tmp_path / "permissoes.json")
    c = Controlador(tmp_path / "overlay.json", s, capturar=capturar, ler=ler, idiomas=lambda: ["pt-BR"],
                    em_fundo=lambda f: f(), depois=lambda f: f(), **extra)
    return c, s, pedidos


def test_nasce_escondido_e_alterna(app, tmp_path):
    c, _, _ = montar(tmp_path)
    assert not c.janela.isVisible()
    c.alternar()
    assert c.janela.isVisible()
    c.alternar()
    assert not c.janela.isVisible()


def test_janela_fica_por_cima_sem_moldura_e_transparente(app, tmp_path):
    j = montar(tmp_path)[0].janela
    for marca in (Qt.FramelessWindowHint, Qt.WindowStaysOnTopHint, Qt.Tool):
        assert j.windowFlags() & marca
    assert j.testAttribute(Qt.WA_TranslucentBackground)


def test_captura_so_a_regiao_escolhida_e_mostra_o_texto(app, tmp_path):
    c, _, pedidos = montar(tmp_path)
    c.escolhida(QRect(10, 20, 120, 40))
    assert pedidos == [QRect(10, 20, 120, 40)]
    assert c.janela.texto.toPlainText() == "bonjour" and c.janela.estado.text() == "Concluído"
    assert c.janela.isVisible()


def test_sem_permissao_nao_abre_selecao_nem_captura(app, tmp_path):
    c, s, pedidos = montar(tmp_path)
    assert s.permitido("captura_tela") and "overlay" in CENTRAIS["captura_tela"]
    s.definir_modo("captura_tela", Modo.NEGAR)
    c.selecionar()
    c.escolhida(QRect(0, 0, 50, 50))
    assert pedidos == [] and c.seletores == [] and "permiss" in c.janela.aviso.text().lower()


def test_regiao_minuscula_e_ignorada(app, tmp_path):
    c, _, pedidos = montar(tmp_path)
    c.escolhida(QRect(0, 0, 4, 4))
    assert pedidos == []


def test_tela_toda_preta_explica_tela_cheia(app, tmp_path):
    lidos = []
    c, _, _ = montar(tmp_path, ler=lambda *a: lidos.append(a), imagem=figura("black"))
    c.escolhida(QRect(0, 0, 120, 40))
    assert lidos == [] and "tela cheia" in c.janela.aviso.text().lower()
    assert c.janela.estado.text() == "Falha"


def test_erro_da_leitura_aparece_sem_derrubar(app, tmp_path):
    def ler(png, idioma):
        raise ocr.ErroOCR("A leitura demorou demais.")

    from simao import ocr
    c, _, _ = montar(tmp_path, ler=ler)
    c.escolhida(QRect(0, 0, 120, 40))
    assert c.janela.estado.text() == "Falha" and "demorou" in c.janela.aviso.text()


def test_cancelar_descarta_o_resultado_que_chega_depois(app, tmp_path):
    fila = []
    c, _, _ = montar(tmp_path)
    c.em_fundo = fila.append
    c.escolhida(QRect(0, 0, 120, 40))
    assert c.janela.estado.text() == "Reconhecendo texto"
    c.cancelar()
    fila[0]()
    assert c.janela.texto.toPlainText() == "" and c.janela.estado.text() == "Aguardando"


def test_reler_usa_a_mesma_imagem_no_idioma_escolhido_sem_capturar_de_novo(app, tmp_path):
    usados = []
    c, _, pedidos = montar(tmp_path, ler=lambda png, idioma: usados.append(idioma) or idioma)
    c.escolhida(QRect(0, 0, 120, 40))
    c.reler()
    assert len(pedidos) == 1 and len(usados) == 2


@pytest.mark.parametrize("como", ["esconder", "economia"])
def test_a_imagem_e_descartada(app, tmp_path, como):
    c, _, _ = montar(tmp_path)
    if como == "economia":
        c.ajustes.economia = True
    c.escolhida(QRect(0, 0, 120, 40))
    if como == "esconder":
        c.esconder()
    assert c._imagem is None
    c.reler()
    assert "de novo" in c.janela.aviso.text()


def test_texto_corrigido_a_mao_e_o_que_se_copia(app, tmp_path):
    copiados = []
    c, _, _ = montar(tmp_path, copiar=copiados.append)
    c.escolhida(QRect(0, 0, 120, 40))
    c.janela.texto.setPlainText("bonsoir")
    c.copiar()
    assert copiados == ["bonsoir"]


def test_copiar_e_gesto_do_dono_e_funciona_com_o_padrao(app, tmp_path):
    # como o Ctrl+C no texto; a permissão de área de transferência vale para o Simão agir sozinho
    copiados = []
    c, s, _ = montar(tmp_path, copiar=copiados.append)
    c.escolhida(QRect(0, 0, 120, 40))
    c.copiar()
    assert copiados == ["bonjour"]


def test_passagem_de_cliques_liga_desliga_e_nao_fica_gravada(app, tmp_path):
    c, _, _ = montar(tmp_path)
    c.alternar()
    c.alternar_cliques()
    assert c.janela.windowFlags() & Qt.WindowTransparentForInput and c.janela.isVisible()
    assert "Ctrl+Alt+T" in c.janela.aviso.text()
    c.alternar_cliques()
    assert not c.janela.windowFlags() & Qt.WindowTransparentForInput
    assert not (tmp_path / "overlay.json").exists() or "cliques" not in json.loads(
        (tmp_path / "overlay.json").read_text(encoding="utf-8"))


def test_compacto_opacidade_e_posicao_ficam_gravados(app, tmp_path):
    c, _, _ = montar(tmp_path)
    c.alternar()
    c.janela.botoes["compacto"].click()
    assert not c.janela.texto.isVisible()
    c.definir_opacidade(0.4)
    c.janela.move(33, 44)
    c.esconder()
    outro = montar(tmp_path)[0]
    assert outro.ajustes.compacto and outro.ajustes.opacidade == 0.4
    assert (outro.ajustes.x, outro.ajustes.y) == (33, 44)
    assert outro.janela.windowOpacity() == pytest.approx(0.4, abs=0.01)


def test_posicao_fora_de_todos_os_monitores_volta_para_a_tela(app, tmp_path):
    atalhos.Ajustes(x=99999, y=99999).salvar(tmp_path / "overlay.json")
    j = montar(tmp_path)[0].janela
    assert app.primaryScreen().availableGeometry().contains(j.pos())


def test_seletor_devolve_a_area_em_coordenadas_da_area_de_trabalho(app):
    escolhidas, canceladas = [], []
    s = Seletor(app.primaryScreen(), escolhidas.append, lambda: canceladas.append(True))
    s.iniciar_em(s.rect().topLeft() + QRect(30, 40, 1, 1).topLeft())
    s.terminar_em(QRect(130, 90, 1, 1).topLeft())
    origem = app.primaryScreen().geometry().topLeft()
    assert escolhidas == [QRect(origem.x() + 30, origem.y() + 40, 100, 50)]
    s.desistir()
    assert canceladas == [True]


# configurações

def test_tela_de_configuracao_explica_o_pacote_de_idioma_e_da_os_links(app, tmp_path):
    c, _, _ = montar(tmp_path)
    abertos = []
    d = DialogoOverlay(c, abrir=abertos.append)
    assert "pt-BR" in d.idiomas.text() and "russo" in d.explicacao.text().lower()
    assert all(url in d.links.text() for url in LINKS.values()) and d.links.openExternalLinks()
    assert all(url.startswith("https://") and "microsoft.com" in url for url in LINKS.values())
    d.botao_idiomas.click()
    assert abertos == ["ms-settings:regionlanguage"]


def test_tela_de_configuracao_recusa_conflito_e_grava_o_que_vale(app, tmp_path):
    c, _, _ = montar(tmp_path)
    d = DialogoOverlay(c)
    d.teclas["selecionar"].setText("Ctrl+Alt+O")
    d.salvar_atalhos()
    assert "conflito" in d.aviso.text().lower() and c.ajustes.atalhos["selecionar"] == "Ctrl+Alt+R"
    d.teclas["selecionar"].setText("Ctrl+Shift+F8")
    d.salvar_atalhos()
    assert c.ajustes.atalhos["selecionar"] == "Ctrl+Shift+F8"


def test_atalhos_sao_registrados_e_os_ocupados_aparecem(app, tmp_path):
    user32 = User32(ocupadas={ord("O")})
    c, _, _ = montar(tmp_path)
    c.ligar_atalhos(windows.Atalhos(App(), user32))
    assert c.ocupados == ["mostrar"] and len(user32.registradas) == len(atalhos.ACOES) - 1
    assert "mostrar" in DialogoOverlay(c).aviso.text().lower()


def test_sem_nenhum_pacote_de_leitura_explica_onde_resolver(app, tmp_path):
    c, _, _ = montar(tmp_path)
    c.idiomas = lambda: []
    c.escolhida(QRect(0, 0, 120, 40))
    assert c.janela.estado.text() == "Falha" and "Overlay" in c.janela.aviso.text()


# instalar pacote pela tela

def test_botao_instala_o_pacote_escolhido_e_atualiza_a_lista(app, tmp_path):
    instalados, pedidos = ["pt-BR"], []

    def instalar(idioma):
        pedidos.append(idioma)
        instalados.append(idioma)

    c, _, _ = montar(tmp_path, instalar=instalar)
    c.idiomas = lambda: list(instalados)
    d = DialogoOverlay(c)
    d.pacote.setCurrentIndex(d.pacote.findData("ru-RU"))
    d.botao_instalar.click()
    assert pedidos == ["ru-RU"] and "ru-RU" in d.idiomas.text() and "ru-RU" in c.lingua
    assert "instalado" in d.resultado.text().lower() and d.botao_instalar.isEnabled()
    assert d.botao_idiomas.text() == "Abrir idiomas do Windows" and d.links.text()


def test_recusa_ou_falha_na_instalacao_aparece_na_tela(app, tmp_path):
    def instalar(idioma):
        raise ocr.ErroOCR("Instalação cancelada.")

    from simao import ocr
    c, _, _ = montar(tmp_path, instalar=instalar)
    d = DialogoOverlay(c)
    d.botao_instalar.click()
    assert "cancelada" in d.resultado.text() and d.botao_instalar.isEnabled()


def test_enquanto_instala_o_botao_fica_desligado_mesmo_reabrindo(app, tmp_path):
    fila = []
    c, _, _ = montar(tmp_path, instalar=lambda i: None)
    d = DialogoOverlay(c)
    c.em_fundo = fila.append
    d.botao_instalar.click()
    assert not d.botao_instalar.isEnabled() and not DialogoOverlay(c).botao_instalar.isEnabled()
    fila[0]()
    assert d.botao_instalar.isEnabled()


def test_instalacao_que_nao_aparece_na_lista_nao_e_dada_como_feita(app, tmp_path):
    c, _, _ = montar(tmp_path, instalar=lambda i: None)
    d = DialogoOverlay(c)
    d.botao_instalar.click()
    assert "reinici" in d.resultado.text().lower()


def test_lista_mostra_quais_idiomas_estao_instalados(app, tmp_path):
    c, _, _ = montar(tmp_path)
    c.idiomas = lambda: ["pt-BR", "en-US"]
    d = DialogoOverlay(c)
    linhas = [d.lista.item(i).text() for i in range(d.lista.count())]
    assert "✔ Inglês (en-US): instalado" in linhas and "✔ pt-BR: instalado" in linhas
    assert "✘ Russo (ru-RU): não instalado" in linhas and len(linhas) == 13
    assert "instalado" in d.pacote.itemText(d.pacote.findData("en-US"))

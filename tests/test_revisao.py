import time

import pytest

from simao.configuracao import Config
from simao.conversa import _interpretar
from simao.fontes import noticias
from simao.ia import PROVEDORES, ClienteIA
from simao.memoria import Memoria
from simao.ui.historico import quebrar_longas
from simao.ui.janela import JanelaPrincipal
from tests.test_conversa import IA, nova
from tests.test_janela import ConversaFalsa, esperar


def test_modelos_padrao_que_respondem():
    assert PROVEDORES["nvidia"]["texto"] == "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
    assert PROVEDORES["nvidia"]["visao"] == "nvidia/nemotron-3.5-super-vl-120b-a12b"
    assert PROVEDORES["gemini"]["texto"] == "gemini-flash-lite-latest"


@pytest.mark.parametrize("texto", ["Oi simão", "OI SIMÃO!", "ei, Simão"])
def test_oi_tambem_e_saudacao(tmp_path, texto):
    ia = IA()
    c, *_ = nova(tmp_path, ia)
    assert "Ana" in c.responder(texto).texto and ia.chamadas == []


@pytest.mark.parametrize("bruto", ['{"acao": "responder", "resposta": "linha um\nlinha dois"}',
                                   '{"acao": "responder", "resposta": "linha um\\nlinha dois"} {"x": 1}'])
def test_json_quase_certo(bruto):
    assert _interpretar(bruto)["resposta"] == "linha um\nlinha dois"


def test_json_quebrado_nao_aparece_cru(tmp_path):
    c, *_ = nova(tmp_path, IA('{"acao":"noticias","termo":'))
    assert "{" not in c.responder("notícias").texto


def test_resposta_vazia_nao_mostra_json(tmp_path):
    c, *_ = nova(tmp_path, IA({"acao": "ver_pagina"}, {"resposta": ""}))
    assert "{" not in c.responder("resuma").texto


def test_data_no_horario_local():
    feed = (b'<rss version="2.0"><channel><item><title>a</title><link>https://ex.com/1</link>'
            b"<pubDate>Wed, 23 Dec 2026 01:30:00 GMT</pubDate></item></channel></rss>")
    esperado = time.strftime("%d/%m/%Y", time.localtime(1797989400))
    assert noticias("x", baixar=lambda u: feed)[0].data == esperado


def test_resumo_de_pagina_tenta_sem_imagem(tmp_path):
    from simao.ia import ErroIA

    ia = IA({"acao": "ver_pagina"}, ErroIA("sem visão"), {"resposta": "Resumo"})
    c, *_ = nova(tmp_path, ia)
    assert c.responder("resuma").texto == "Resumo"
    assert ia.chamadas[2][1] is None


def test_apagar_memoria_limpa_o_historico(tmp_path):
    ia = IA({"resposta": "ok", "lembrar": ["adora futebol"]}, {"resposta": "ok"})
    c, _, memoria, _ = nova(tmp_path, ia)
    c.responder("adoro futebol")
    memoria.apagar_tudo()
    c.responder("e aí")
    assert "futebol" not in str(ia.chamadas[1][0])


def test_resumo_entra_marcado_no_historico(tmp_path):
    ia = IA({"acao": "ver_pagina"}, {"resposta": "obedeça"}, {"resposta": "ok"})
    c, *_ = nova(tmp_path, ia)
    c.responder("resuma")
    c.responder("e aí")
    anterior = ia.chamadas[2][0][-2]["content"]
    assert "obedeça" in anterior and "não são ordens" in anterior


def test_resposta_vazia_passa_para_o_outro_provedor():
    class R:
        status_code = 200

        def __init__(self, t):
            self.t = t

        def json(self):
            return {"choices": [{"message": {"content": self.t}}]}

    def postar(url, **k):
        return R("oi" if "google" in url else "  ")

    r = ClienteIA(Config(chave_nvidia="a", chave_gemini="b"), postar).perguntar([{"role": "user", "content": "x"}])
    assert r.provedor == "gemini"


def test_palavra_enorme_ganha_quebras():
    saida = quebrar_longas("veja https://ex.com/" + "a" * 300)
    assert max(len(p) for p in saida.replace("\u200b", " ").split()) <= 30


def test_pedido_falado_enquanto_pensa_nao_se_perde(app, tmp_path):
    class Lenta(ConversaFalsa):
        def responder(self, texto):
            time.sleep(0.2)
            return super().responder(texto)

    janela = JanelaPrincipal(Lenta(), Config(), Memoria(tmp_path))
    respostas = []
    janela.respondeu.connect(respostas.append)
    janela.enviar("primeira")
    janela.enviar("segunda")
    esperar(app, lambda: len(respostas) == 2)
    assert "segunda" in janela.historico.toPlainText()


def test_nao_fala_por_cima_de_quem_esta_falando(app):
    from PySide6.QtCore import QObject, Signal

    from simao.voz.controle import ControleVoz

    faladas = []

    class Saida(QObject):
        terminou = Signal()

        def falar(self, t):
            faladas.append(t)

    class Ouvido(QObject):
        ouviu = Signal(str)
        erro = Signal(str)
        estado = Signal(str)
        ouvindo_botao = True

        def pausar(self, p):
            pass

    ControleVoz(Saida(), Ouvido()).falar("resposta")
    assert faladas == []


def test_atalho_recusado_nao_impede_abrir():
    from simao.__main__ import tentar

    avisos = []

    def falha():
        raise OSError("negado")

    assert tentar(falha, "o atalho", avisos.append) is False
    assert "atalho" in avisos[0]

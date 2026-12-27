import time

import pytest
import requests

from simao import chaves
from simao.configuracao import Config
from simao.ia import ClienteIA, ErroIA
from simao.memoria import Memoria
from simao.ui.configuracoes import DialogoConfiguracoes


class R:
    def __init__(self, status, texto=""):
        self.status_code, self.text = status, texto


def web(resposta, chamadas):
    def pedir(url, **kw):
        chamadas.append((url, kw))
        if isinstance(resposta, Exception):
            raise resposta
        return resposta

    return dict(pegar=pedir, postar=pedir)


@pytest.mark.parametrize("provedor", ["gemini", "nvidia"])
@pytest.mark.parametrize("resposta,ok,trecho", [
    (R(200), True, "funcionando"),
    (R(401), False, "recusada"),
    (R(403), False, "recusada"),
    (R(400, "API key not valid. Please pass a valid API key."), False, "recusada"),
    (R(429), False, "limite"),
    (R(503), False, "problema"),
    (requests.ConnectionError("segredo-abc"), False, "internet"),
    (requests.Timeout(), False, "demorou"),
])
def test_resultado_do_teste(provedor, resposta, ok, trecho):
    certo, frase = chaves.testar(provedor, "segredo-abc", **web(resposta, []))
    assert certo is ok and trecho in frase and "segredo-abc" not in frase


def test_a_chave_vai_no_cabecalho_nunca_no_endereco():
    for provedor in ("gemini", "nvidia"):
        chamadas = []
        chaves.testar(provedor, "  segredo-abc  ", **web(R(200), chamadas))
        url, kw = chamadas[0]
        assert "segredo" not in url and "segredo-abc" in str(kw["headers"]) and kw["timeout"]


@pytest.mark.parametrize("chave,trecho", [("", "Cole a chave"), ("abc def", "espaço")])
def test_chave_mal_colada_nem_sai_do_computador(chave, trecho):
    chamadas = []
    ok, frase = chaves.testar("gemini", chave, **web(R(200), chamadas))
    assert not ok and trecho in frase and chamadas == []


def test_conversa_por_texto_diz_chave_recusada_no_erro_400():
    ia = ClienteIA(Config(chave_gemini="x"), lambda *a, **k: R(400, "API key not valid"))
    with pytest.raises(ErroIA, match="chave recusada"):
        ia.perguntar([{"role": "user", "content": "oi"}])


@pytest.mark.parametrize("erro,trecho", [(requests.ConnectionError(), "internet"), (requests.Timeout(), "demorou")])
def test_conversa_por_texto_separa_sem_internet_de_demora(erro, trecho):
    def postar(*a, **k):
        raise erro

    with pytest.raises(ErroIA, match=trecho):
        ClienteIA(Config(chave_nvidia="x"), postar).perguntar([{"role": "user", "content": "oi"}])


def test_botao_testar_usa_o_que_esta_no_campo(app, tmp_path):
    pedidos = []
    dialogo = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=lambda c: None,
                                   testar=lambda p, c, modelo: pedidos.append((p, c)) or (True, "Deu certo"))
    dialogo.gemini.setText("nova")
    dialogo.testar_gemini.click()
    fim = time.time() + 3
    while "Deu certo" not in dialogo.resultado_gemini.text() and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    assert dialogo.resultado_gemini.text() == "Deu certo" and pedidos == [("gemini", "nova")]
    assert dialogo.testar_gemini.isEnabled()

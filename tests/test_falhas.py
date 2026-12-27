import asyncio
import socket

import pytest
import requests

from simao import falhas


class Api(Exception):
    def __init__(self, code, texto=""):
        super().__init__(f"{code} {texto}")
        self.code = code


@pytest.mark.parametrize("erro,tipo", [
    (Api(1007, "API key not valid. Please pass a valid API key."), "chave"),
    (Api(403, "PERMISSION_DENIED"), "chave"),
    (Api(1011, "You exceeded your current quota"), "cota"),
    (Api(429), "cota"),
    (Api(1008, "models/x is not found for API version"), "modelo"),
    (Api(503, "unavailable"), "servico"),
    (socket.gaierror("getaddrinfo failed"), "internet"),
    (ConnectionError("caiu"), "internet"),
    (asyncio.TimeoutError(), "internet"),
    (requests.ConnectionError(), "internet"),
    (Api(1006, "abnormal closure"), "internet"),
    (RuntimeError("sabe-se lá"), "outro"),
])
def test_tipo_da_falha(erro, tipo):
    assert falhas.tipo(erro) == tipo


def test_cada_tipo_tem_mensagem_propria():
    tipos = ["internet", "cota", "chave", "modelo", "servico", "microfone", "som", "sem_resposta", "outro"]
    mensagens = [falhas.mensagem(t) for t in tipos]
    assert len(set(mensagens)) == len(tipos)


def test_erro_do_botao_falar_separa_microfone_de_download():
    import sounddevice as sd

    assert "microfone" in falhas.mensagem_da_escuta(sd.PortAudioError("x")).lower()
    assert "internet" in falhas.mensagem_da_escuta(requests.ConnectionError()).lower()
    for erro in (sd.PortAudioError("x"), requests.ConnectionError(), ValueError()):
        assert "escrever" in falhas.mensagem_da_escuta(erro)

import base64

import requests

from simao.configuracao import Config
from simao.voz.transcricao import TranscritorGoogle, palavras
from tests.test_silencio_e_eco import viva_de
import numpy as np

AUDIO = np.zeros(1600, dtype=np.float32)


def test_lista_junta_nome_cidade_e_suas_palavras():
    config = Config(nome_usuario="Ana", vocabulario="Recife, RustyFiles\n ana ,, Sergipe")
    assert palavras(config, "Aracaju") == ["Simão", "Ana", "Aracaju", "Recife", "RustyFiles", "Sergipe"]
    assert len(palavras(Config(vocabulario=",".join(f"p{i}" for i in range(99))))) == 40


class R:
    status_code = 200

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": " abra o RustyFiles \n"}]}}]}


def test_padrao_e_o_computador():
    chamadas = []
    t = TranscritorGoogle(Config(chave_gemini="x"), lambda a: "local", list, postar=lambda *a, **k: chamadas.append(1))
    assert t(AUDIO) == "local" and chamadas == []


def test_google_quando_escolhido_recebe_audio_e_palavras():
    pedidos = []

    def postar(url, headers, json, timeout):
        pedidos.append((url, headers, json))
        return R()

    t = TranscritorGoogle(Config(chave_gemini="x", transcritor="google"), lambda a: "local",
                          lambda: ["RustyFiles"], postar=postar)
    assert t(AUDIO) == "abra o RustyFiles"
    partes = pedidos[0][2]["contents"][0]["parts"]
    assert "RustyFiles" in partes[0]["text"]
    assert base64.b64decode(partes[1]["inline_data"]["data"])[:4] == b"RIFF"
    assert "x" not in pedidos[0][0]  # a chave vai no cabeçalho, não no endereço


def test_google_falhando_usa_o_computador():
    def postar(*a, **k):
        raise requests.Timeout()

    config = Config(chave_gemini="x", transcritor="google")
    assert TranscritorGoogle(config, lambda a: "local", list, postar=postar)(AUDIO) == "local"


def test_conversa_ao_vivo_recebe_a_lista(app, tmp_path):
    viva = viva_de(tmp_path, vocabulario="RustyFiles")
    cfg = viva._configuracao()
    assert "RustyFiles" in cfg["input_audio_transcription"]["custom_vocabulary"]
    assert "RustyFiles" in cfg["system_instruction"]

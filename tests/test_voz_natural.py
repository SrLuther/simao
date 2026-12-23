import threading
import time
from types import SimpleNamespace

import pytest

from simao.configuracao import Config
from simao.voz import natural
from simao.voz.natural import VozNatural

from tests.test_vivo import Reserva, esperar


class Cota(Exception):
    status_code = 429


def cliente_falso(registro, falham=()):
    def criar(api_key, http_options):
        registro.append(http_options)

        def create(model, **_):
            registro.append(model)
            if model in falham:
                raise Cota("Rate limit exceeded")
            return SimpleNamespace(output_audio=SimpleNamespace(data="d2F2"))

        return SimpleNamespace(interactions=SimpleNamespace(create=create))

    return criar


@pytest.fixture(autouse=True)
def cota_zerada():
    natural._sem_cota.clear()


def modelos(registro):
    return [x for x in registro if isinstance(x, str)]


def test_nao_deixa_a_biblioteca_ficar_tentando():
    registro = []
    natural._sintetizar("oi", "Puck", "x", criar=cliente_falso(registro))
    assert registro[0]["retry_options"] == {"attempts": 1}


def test_modelo_sem_cota_nao_e_tentado_de_novo():
    primeiro, segundo = natural.MODELOS
    registro = []
    criar = cliente_falso(registro, falham=(primeiro,))
    assert natural._sintetizar("oi", "Puck", "x", criar=criar) == b"wav"
    natural._sintetizar("oi", "Puck", "x", criar=criar)
    assert modelos(registro) == [primeiro, segundo, segundo]


def test_sem_cota_nenhuma_falha_na_hora():
    registro = []
    criar = cliente_falso(registro, falham=natural.MODELOS)
    for _ in range(2):
        with pytest.raises(Exception):
            natural._sintetizar("oi", "Puck", "x", criar=criar)
    assert modelos(registro) == list(natural.MODELOS)


def test_voz_natural_que_nao_responde_passa_para_a_do_windows(app):
    solta, tocados, reserva = threading.Event(), [], Reserva()

    def presa(t, v, k):
        solta.wait(5)
        return b"wav"

    voz = VozNatural(Config(chave_gemini="x"), reserva, sintetizar=presa,
                     tocar=lambda audio, parar: tocados.append(audio), prazo=lambda texto: 0.1)
    voz.falar("oi")
    esperar(app, lambda: reserva.ditas == ["oi"])
    assert not voz.preparando
    solta.set()  # a resposta atrasada não pode falar por cima
    time.sleep(0.2)
    app.processEvents()
    assert tocados == [] and reserva.ditas == ["oi"]

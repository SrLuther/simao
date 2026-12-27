"""Integridade dos áudios e volta do microfone depois de cada um."""
import wave

import numpy as np
import pytest

from simao.configuracao import Config
from simao.voz import avisos, vivo
from tests.test_robustez_vivo import Cliente, Ferramentas, montar, rapido  # noqa: F401

SOM = b"\x10\x00" * 100


def test_sao_oito():
    assert len(avisos.TEXTOS) == 8


@pytest.mark.parametrize("nome", avisos.TEXTOS)
def test_formato_duracao_e_volume(nome):
    with wave.open(str(avisos.caminho(nome))) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (24000, 1, 2)
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768
    assert 1.0 < len(a) / 24000 < 5.0, "aviso longo deixa o microfone mudo por muito tempo"
    assert -12 < 20 * np.log10(np.abs(a).max()) < -0.1  # audível e sem estourar
    assert -30 < 20 * np.log10(np.sqrt(np.mean(a * a))) < -15


def test_defeituoso_e_recusado(tmp_path, monkeypatch):
    ruim = tmp_path / "x.wav"
    ruim.write_bytes(b"nada")
    monkeypatch.setattr(avisos, "caminho", lambda n: ruim)
    assert avisos.problemas() and avisos.tocar("internet") == 0.0


def test_os_oito_estao_integros():
    assert avisos.problemas() == []


def nova(tocar):
    return vivo.ConversaViva(Config(chave_gemini="x"), Ferramentas(), tocar_aviso=tocar)


@pytest.mark.parametrize("nome", avisos.TEXTOS)
def test_microfone_volta_depois_do_aviso(nome):
    viva = nova(lambda n: 2.0)
    viva._avisar_som(nome, agora=50.0)
    assert viva.filtrar(SOM, 51.0) == bytes(len(SOM))
    assert viva.filtrar(SOM, 52.0 + vivo.CAUDA_S + 0.01) == SOM


@pytest.mark.parametrize("erro", [RuntimeError("sem som"), OSError("x"), ValueError("y")])
def test_aviso_que_falha_nao_deixa_o_microfone_mudo(erro):
    def quebrado(n):
        raise erro

    viva = nova(quebrado)
    viva._avisar_som("internet", agora=50.0)
    assert viva.filtrar(SOM, 50.1) == SOM


def test_aviso_nao_reativa_microfone_silenciado():
    viva = nova(lambda n: 1.0)
    viva.mudo = True
    viva._avisar_som("voltou", agora=50.0)
    assert viva.filtrar(SOM, 60.0) == bytes(len(SOM))


def test_aviso_quebrado_nao_impede_a_reconexao(app):
    cliente = Cliente(ConnectionError("x"))
    viva, rodar, visto = montar(cliente)

    def quebrado(n):
        raise RuntimeError("sem som")

    viva._tocar_aviso = quebrado
    rodar()
    assert len(cliente.tentativas) == 2 and visto.erros == []

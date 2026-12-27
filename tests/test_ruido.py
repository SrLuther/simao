"""O vigia só espera resposta quando houve um pedido de verdade."""
import time

import pytest

from simao.voz.ruido import classificar
from tests.test_robustez_vivo import Cliente, montar, msg, rapido  # noqa: F401


BARULHOS = ["", "  ", "...", "<noise>", "[ruído]", "(tosse)", "hmm", "Ahn, uh.", "ครับ", "嗯", "é"]


@pytest.mark.parametrize("texto", BARULHOS)
def test_barulho_nao_e_fala(texto):
    assert classificar(texto) == "nada"


@pytest.mark.parametrize("texto", ["Obrigado.", "tá", "the", "Beleza!"])
def test_uma_palavra_solta_e_fala_fraca(texto):
    assert classificar(texto) == "fraca"


@pytest.mark.parametrize("texto", ["que horas são?", "Sim.", "não", "para", "notícias", "abre downloads"])
def test_pedido(texto):
    assert classificar(texto) == "pedido"


def test_sem_som_no_microfone_frase_curta_e_duvidosa():
    assert classificar("you know", voz_s=0.0) == "fraca"
    assert classificar("you know", voz_s=1.0) == "pedido"
    assert classificar("que horas são agora", voz_s=0.0) == "pedido"  # microfone baixo não perde o pedido


def sem_reconectar(app, *roteiro):
    cliente = Cliente([*roteiro, 0.6, ConnectionError("fim do teste")])
    viva, rodar, visto = montar(cliente)
    inicio = time.monotonic()
    rodar()
    return time.monotonic() - inicio >= 0.6


@pytest.mark.parametrize("barulho", ["<noise>", "hmm", "ครับ", "Obrigado."])
def test_barulho_nao_reconecta(app, barulho):
    assert sem_reconectar(app, msg(ouvi=barulho))


def test_quem_insiste_com_uma_palavra_e_atendido(app, monkeypatch):
    from simao.voz import vivo

    monkeypatch.setattr(vivo, "PAUSA_S", 0.05)
    cliente = Cliente([msg(ouvi="alô"), 0.1, msg(ouvi="ei")])
    viva, rodar, visto = montar(cliente, limite=3)
    rodar()
    assert len(cliente.tentativas) == 2


def test_barulho_depois_do_pedido_nao_adia_a_recuperacao(app):
    import time

    passos = [msg(ouvi="que horas são?")]
    for _ in range(30):
        passos += [0.05, msg(ouvi=" hmm")]
    cliente = Cliente(passos)
    viva, rodar, visto = montar(cliente, limite=3)
    inicio = time.monotonic()
    rodar()
    assert len(cliente.tentativas) == 2 and time.monotonic() - inicio < 1.0


def test_palavras_soltas_distantes_nao_sao_insistencia(app, monkeypatch):
    from simao.voz import vivo

    monkeypatch.setattr(vivo, "PAUSA_S", 0.05)
    monkeypatch.setattr(vivo, "INSISTE_S", 0.1)
    assert sem_reconectar(app, msg(ouvi="alô"), 0.3, msg(ouvi="ei"))

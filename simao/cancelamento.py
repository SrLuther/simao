"""Cancelamento combinado: quem demora confere, antes de cada efeito, se ainda deve continuar."""
import contextlib
import threading

_atual = threading.local()


class Cancelada(BaseException):
    """Não é Exception: os "tratou o erro e segue" do caminho não podem engolir o cancelamento."""


def usar(evento: threading.Event, esperando: threading.Event | None = None):
    _atual.evento, _atual.esperando = evento, esperando


@contextlib.contextmanager
def esperando_a_pessoa():
    """Enquanto há uma pergunta na tela, o prazo da ação não corre."""
    esperando = getattr(_atual, "esperando", None)
    if esperando:
        esperando.set()
    try:
        yield
    finally:
        if esperando:
            esperando.clear()


def cancelada() -> bool:
    evento = getattr(_atual, "evento", None)
    return bool(evento and evento.is_set())


def conferir():
    """Chamar só onde ainda não houve efeito: quem vê o cancelamento garante que nada foi feito."""
    if cancelada():
        raise Cancelada

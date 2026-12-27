"""Cancelamento combinado: quem demora confere, antes de cada efeito, se ainda deve continuar."""
import threading

_atual = threading.local()


class Cancelada(BaseException):
    """Não é Exception: os "tratou o erro e segue" do caminho não podem engolir o cancelamento."""


def usar(evento: threading.Event):
    _atual.evento = evento


def cancelada() -> bool:
    evento = getattr(_atual, "evento", None)
    return bool(evento and evento.is_set())


def conferir():
    """Chamar só onde ainda não houve efeito: quem vê o cancelamento garante que nada foi feito."""
    if cancelada():
        raise Cancelada

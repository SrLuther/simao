"""Núcleo central de ferramentas do Simão."""
from . import adaptadores
from .basicas import BASICAS
from .catalogo import Catalogo, Evento, validar
from .contrato import Contexto, ErroRegistro, Ferramenta, Parametro, Resultado, Risco


def catalogo_padrao() -> Catalogo:
    """Um catálogo com as ferramentas básicas. Módulos entram aqui, escritos um a um: nada é
    procurado em disco nem baixado."""
    catalogo = Catalogo()
    for ferramenta in BASICAS:
        catalogo.registrar(ferramenta)
    return catalogo


PADRAO = catalogo_padrao()  # o do aplicativo, usado pelo texto e pela voz

__all__ = ["BASICAS", "PADRAO", "Catalogo", "Contexto", "ErroRegistro", "Evento", "Ferramenta", "Parametro",
           "Resultado", "Risco", "adaptadores", "catalogo_padrao", "validar"]

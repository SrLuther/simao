"""Controle das ações da conversa ao vivo: prazo, cancelamento, sem repetição e sem resposta trocada."""
import asyncio
import logging
import threading
import time
from dataclasses import dataclass, field

from .. import cancelamento, registro
from ..nucleo import PADRAO

CARENCIA_S = 1.0  # depois de pedir o cancelamento, quanto esperar a ação parar
VALE_S = 300  # por quanto tempo vale lembrar que um pedido já terminou sem a resposta chegar
CANCELADA = "Isso demorou demais e cancelei antes de concluir."
AINDA = ("Isso demorou demais. A ação ainda está em execução e não foi cancelada; não peça de novo. "
         "Aviso na tela se ela terminar.")
AINDA_CONSULTA = "Isso demorou demais. A consulta ainda está em execução e não foi cancelada."
EXECUTANDO = "Esse pedido ainda está em execução; não comecei outro."
ANTERIOR = "Um pedido anterior do mesmo tipo ainda está em execução; não iniciei outro."
JA_TERMINOU = "Esse pedido já tinha terminado, por isso não repeti. Resultado de antes: {}"
FALHOU = "Não consegui fazer isso agora."
log = logging.getLogger(__name__)


@dataclass(eq=False)
class Execucao:
    nome: str
    chave: tuple = ()
    texto: str = ""  # o que responder ao modelo
    resultado: str = ""
    cancelar: threading.Event = field(default_factory=threading.Event)
    terminou: threading.Event = field(default_factory=threading.Event)
    esperando: threading.Event = field(default_factory=threading.Event)  # há uma pergunta na tela
    cancelada: bool = False
    atrasada: bool = False  # ninguém está mais esperando por ela
    terminou_em: float = 0.0


class Acoes:
    """Vive mais que uma conversa: a ação presa continua conhecida depois de reconectar."""

    def __init__(self, ao_terminar_atrasada=lambda nome, texto: None, altera=PADRAO.altera):
        self._avisar, self._altera = ao_terminar_atrasada, altera
        self._guardadas: dict[tuple, Execucao] = {}
        self._trava = threading.Lock()

    def em_execucao(self) -> list[str]:
        with self._trava:
            return [e.nome for e in self._guardadas.values() if not e.terminou.is_set()]

    def entregue(self, ex: Execucao):
        """O modelo recebeu a resposta: o mesmo pedido pode ser feito de novo."""
        with self._trava:
            if ex.terminou.is_set():
                self._tirar(ex)

    def _tirar(self, ex: Execucao):
        if self._guardadas.get(ex.chave) is ex:
            del self._guardadas[ex.chave]

    def _recusa(self, nome: str, chave: tuple) -> str:
        agora = time.monotonic()
        for ex in list(self._guardadas.values()):
            if ex.terminou.is_set() and (not self._altera(ex.nome) or agora - ex.terminou_em > VALE_S):
                self._tirar(ex)
        mesma = self._guardadas.get(chave)
        if mesma and not mesma.terminou.is_set():
            return EXECUTANDO
        if self._altera(nome) and any(e.nome == nome and not e.terminou.is_set() for e in self._guardadas.values()):
            return ANTERIOR
        if mesma:  # terminou e ninguém soube: conta agora, só esta vez
            self._tirar(mesma)
            return JA_TERMINOU.format(mesma.resultado)
        return ""

    async def executar(self, nome: str, args: dict, funcao, prazo: float) -> Execucao:
        chave = (nome, tuple(sorted((k, " ".join(str(v).split()).casefold()) for k, v in args.items())))
        with self._trava:
            recusa = self._recusa(nome, chave)
            if recusa:
                log.warning("ação %s não repetida", nome)
                return Execucao(nome, texto=recusa)
            ex = self._guardadas[chave] = Execucao(nome, chave)
        inicio = time.monotonic()
        threading.Thread(target=self._rodar, args=(ex, funcao), daemon=True).start()
        try:
            if not await self._aguardar(ex, prazo):
                ex.cancelar.set()
                await self._aguardar(ex, CARENCIA_S)
        except asyncio.CancelledError:  # a conversa caiu: a ação segue, e continua sob controle
            with self._trava:
                ex.atrasada = not ex.terminou.is_set()
            raise
        with self._trava:
            ex.atrasada = not ex.terminou.is_set()
        if ex.atrasada:
            log.error("ação %s passou do prazo e não pôde ser cancelada", nome)
            ex.texto = AINDA if self._altera(nome) else AINDA_CONSULTA
        elif ex.cancelada:
            log.error("ação %s passou do prazo e foi cancelada", nome)
            ex.texto = CANCELADA
        else:
            log.info("ação %s em %.1f s", nome, time.monotonic() - inicio)
            ex.texto = ex.resultado
        return ex

    @staticmethod
    async def _aguardar(ex: Execucao, segundos: float) -> bool:
        fim = time.monotonic() + segundos
        while not ex.terminou.is_set() and time.monotonic() < fim:
            antes = time.monotonic()
            await asyncio.sleep(0.02)
            if ex.esperando.is_set():
                fim += time.monotonic() - antes
        return ex.terminou.is_set()

    def _rodar(self, ex: Execucao, funcao):
        cancelamento.usar(ex.cancelar, ex.esperando)
        resultado, cancelada = FALHOU, False
        try:
            resultado = funcao()
        except cancelamento.Cancelada:
            cancelada = True
        except Exception as erro:
            log.error("ação %s falhou: %s", ex.nome, registro.resumo(erro))
        with self._trava:
            ex.resultado, ex.cancelada, ex.terminou_em = resultado, cancelada, time.monotonic()
            ex.terminou.set()
            atrasada = ex.atrasada
            if cancelada or (atrasada and not self._altera(ex.nome)):
                self._tirar(ex)  # consulta atrasada é descartada, nunca respondida a outro pedido
        if atrasada and self._altera(ex.nome) and not cancelada:
            log.warning("ação %s terminou depois do prazo", ex.nome)
            self._avisar(ex.nome, resultado)

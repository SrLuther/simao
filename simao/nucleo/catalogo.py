"""Registro central: guarda as ferramentas, confere os parâmetros e executa."""
import logging
import math
import re
import threading
import time
import uuid
from dataclasses import dataclass

from .. import cancelamento, registro
from ..fontes import ErroFonte
from ..ia import ErroIA
from .seguranca import Estado, Negada, Seguranca
from .contrato import CANAIS, CANCELAMENTOS, TIPOS, Contexto, ErroRegistro, Ferramenta, Resultado, Risco

_NOME = re.compile(r"[a-z][a-z0-9_]{0,63}")
INEXISTENTE = "Essa função não existe."
INVALIDO = "Não entendi os dados desse pedido."
NEGADA = "Não tenho permissão para fazer isso."
FALHOU = "Não consegui fazer isso agora."
_SEM_TELA = Seguranca()  # quem não trouxer a própria política fica com o padrão, sem poder perguntar
# requisito que, faltando o serviço, tira a ferramenta de uso
_SERVICOS = {"agenda": "agenda"}
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Evento:
    """O que a auditoria fica sabendo. Sem parâmetros nem resultado: podem ser dados da pessoa."""
    ferramenta: str
    canal: str
    ok: bool
    codigo: str
    risco: Risco | None
    operacao: str = ""
    estado: Estado | None = None


def _converter(valor, tipo: str):
    """Levanta ValueError se o valor não serve."""
    if valor is None:
        valor = ""
    if not isinstance(valor, (str, int, float)):
        raise ValueError
    texto = str(valor).strip()
    if tipo == "texto" or not texto:
        return texto
    if tipo == "inteiro":
        return int(texto)
    if tipo == "numero":
        numero = float(texto)
        if not math.isfinite(numero):
            raise ValueError
        return numero
    simples = texto.casefold()
    if simples in ("true", "sim"):
        return True
    if simples in ("false", "não", "nao"):
        return False
    raise ValueError


def validar(ferramenta: Ferramenta, args) -> dict:
    """Só o que foi declarado, já no tipo certo."""
    args = {} if args is None else args
    if not isinstance(args, dict):
        raise ValueError("parâmetros")
    limpos = {}
    for p in ferramenta.parametros:
        if p.nome in args:
            valor = _converter(args[p.nome], p.tipo)
            if isinstance(valor, str) and len(valor) > p.maximo:
                raise ValueError(p.nome)
            limpos[p.nome] = valor
        if p.obrigatorio and limpos.get(p.nome, "") == "":
            raise ValueError(p.nome)
    return limpos


class Catalogo:
    def __init__(self):
        self._itens: dict[str, Ferramenta] = {}
        self._trava = threading.RLock()
        self._observadores = []
        # regra extra, por cima da política: devolve o motivo da recusa, ou "" para deixar
        self.autorizar = lambda ferramenta, args, contexto: ""

    def registrar(self, f: Ferramenta):
        nomes = [p.nome for p in f.parametros]
        problemas = (
            (not _NOME.fullmatch(f.nome), "identificador inválido"),
            (not f.descricao or not f.categoria or not callable(f.executar), "contrato incompleto"),
            (len(set(nomes)) != len(nomes), "parâmetro repetido"),
            (any(p.tipo not in TIPOS for p in f.parametros), "tipo de parâmetro desconhecido"),
            (not set(f.canais) <= set(CANAIS), "canal desconhecido"),
            (f.cancelamento not in CANCELAMENTOS, "cancelamento desconhecido"),
            (f.prazo_s is not None and f.prazo_s <= 0, "prazo inválido"),
            (f.termo_texto != "" and f.termo_texto not in nomes, "termo aponta para parâmetro que não existe"),
        )
        for errado, motivo in problemas:
            if errado:
                raise ErroRegistro(f"{f.nome!r}: {motivo}")
        with self._trava:
            if f.nome in self._itens:
                raise ErroRegistro(f"{f.nome!r} já está registrada")
            if f.acao_texto and self.por_acao_texto(f.acao_texto):
                raise ErroRegistro(f"ação de texto {f.acao_texto!r} já está em uso")
            self._itens[f.nome] = f

    def remover(self, nome: str):
        with self._trava:
            f = self._itens.get(nome)
            if f is None or f.protegida:
                raise ErroRegistro(f"{nome!r} não pode ser removida")
            del self._itens[nome]

    def obter(self, nome: str) -> Ferramenta | None:
        with self._trava:
            return self._itens.get(nome)

    def listar(self, canal: str = "", categoria: str = "") -> list[Ferramenta]:
        with self._trava:
            return [f for f in self._itens.values()
                    if (not canal or canal in f.canais) and (not categoria or f.categoria == categoria)]

    def nomes(self) -> list[str]:
        return [f.nome for f in self.listar()]

    def por_acao_texto(self, acao: str) -> Ferramenta | None:
        return next((f for f in self.listar(canal="texto") if acao and f.acao_texto == acao), None)

    def altera(self, nome: str) -> bool:
        f = self.obter(nome)
        return bool(f and f.altera)

    def disponivel(self, f: Ferramenta, contexto: Contexto) -> bool:
        return contexto.canal in f.canais and all(
            getattr(contexto.servicos, _SERVICOS[r], None) for r in f.requisitos if r in _SERVICOS)

    def observar(self, observador):
        """Recebe um Evento por execução."""
        self._observadores.append(observador)

    def executar(self, nome: str, args, contexto: Contexto) -> Resultado:
        """Sempre devolve um Resultado. Só o cancelamento atravessa."""
        f = self.obter(nome)
        politica = getattr(contexto.servicos, "seguranca", None) or _SEM_TELA
        operacao, inicio, nota = uuid.uuid4().hex[:8], time.monotonic(), {}

        def anotar(estado, erro=""):
            # o histórico guarda o que precisou de decisão, o que foi barrado e o que tem efeito
            if f and (f.altera or nota.get("decisao") or estado != Estado.CONCLUIDA):
                politica.anotar(f.nome, operacao, f.risco, estado,
                                duracao_ms=int((time.monotonic() - inicio) * 1000), erro=erro, **nota)

        try:
            r = self._executar(f, args, contexto, politica, operacao, nota)
        except cancelamento.Cancelada:
            anotar(Estado.CANCELADA)
            raise
        r.operacao = operacao
        if r.estado is None:
            if r.ok:
                r.estado = Estado.CONCLUIDA
            elif r.codigo == "falha" and f and f.altera:
                r.estado = Estado.INDETERMINADA  # quebrou no meio: pode ter feito parte
            else:
                r.estado = Estado.FALHOU
        if r.codigo not in ("inexistente", "parametros"):
            anotar(r.estado, "" if r.ok else r.codigo)
        evento = Evento(f.nome if f else "desconhecida", contexto.canal, r.ok, r.codigo, f.risco if f else None,
                        operacao, r.estado)
        for observador in list(self._observadores):
            try:
                observador(evento)
            except Exception as erro:
                log.warning("observador falhou: %s", registro.resumo(erro))
        return r

    def _executar(self, f, args, contexto, politica, operacao, nota) -> Resultado:
        if f is None or not self.disponivel(f, contexto):
            return Resultado(INEXISTENTE, ok=False, codigo="inexistente")
        try:
            limpos = validar(f, args)
        except ValueError:
            return Resultado(INVALIDO, ok=False, codigo="parametros")
        cancelamento.conferir()
        try:
            motivo = self.autorizar(f, limpos, contexto)
            if not motivo:
                politica.autorizar(f, limpos, operacao, nota)
        except Negada as recusa:
            return Resultado(str(recusa), ok=False, codigo="negada", estado=recusa.estado)
        except Exception as erro:  # na dúvida, não faz
            log.error("autorização falhou: %s", registro.resumo(erro))
            motivo = NEGADA
        if motivo:
            return Resultado(motivo, ok=False, codigo="negada", estado=Estado.BLOQUEADA)
        try:
            r = f.executar(contexto, limpos)
            if not isinstance(r, Resultado):
                raise TypeError(f"{f.nome} não devolveu um Resultado")
            return r
        except ErroFonte as erro:
            return Resultado(str(erro), ok=False, codigo="fonte", erro=erro)
        except ErroIA as erro:
            return Resultado(str(erro), ok=False, codigo="ia", erro=erro)
        except Exception as erro:
            return Resultado(FALHOU, ok=False, codigo="falha", erro=erro)

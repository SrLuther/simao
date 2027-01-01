"""Tarefas de vários passos (etapa 2B.2): plano, execução supervisionada, controle e retomada.

Cada passo passa pelo catálogo, e portanto pela política. Os parâmetros ficam fixos desde o plano: o que
um passo lê não muda o que os seguintes fazem.
"""
import json
import logging
import os
import re
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

from .. import cancelamento, registro
from ..configuracao import gravar_json
from ..memoria import sensivel
from .catalogo import validar
from .contrato import Contexto, Risco
from .seguranca import PROPRIAS, Estado, Nivel, Pedido, Resposta

MAXIMO_PASSOS = 8
MAXIMO_TAREFAS = 30
MAXIMO_RESULTADO = 300  # caracteres guardados de cada resultado
TOLERANCIA_ROTINA = timedelta(minutes=10)  # aberto depois disso, a rotina do dia não dispara
log = logging.getLogger(__name__)

PLANEJADOR = """Você planeja tarefas para o Simão. Agora: {agora}.
Use somente estas ferramentas:
{ferramentas}
Responda só com um objeto JSON:
{{"passos": [{{"ferramenta": "nome", "parametros": {{}}, "porque": "motivo curto", "depende": []}}], "resposta": ""}}
No máximo {maximo} passos, na ordem de execução. "depende" lista os números (a partir de 1) dos passos
anteriores que precisam dar certo. Um passo não recebe o resultado de outro: escreva os parâmetros
completos agora. Nunca invente dia, horário, nome ou caminho que não foi dito. Se as ferramentas não dão
conta, devolva "passos" vazio e explique em "resposta"."""


class Situacao(str, Enum):
    PLANEJADA = "planejada"
    AGUARDANDO = "aguardando_aprovacao"
    EXECUTANDO = "em_execucao"
    PAUSADA = "pausada"
    CANCELANDO = "cancelando"
    CANCELADA = "cancelada"
    CONCLUIDA = "concluida"
    PARCIAL = "parcialmente_concluida"
    FALHOU = "falhou"


_ENCERRADAS = (Situacao.CANCELADA, Situacao.CONCLUIDA)


# datas têm 8 dígitos seguidos e seriam confundidas com número de documento
_DATA = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?|\d{2}/\d{2}/\d{4})(?!\d)")


def _falado(valor) -> str:
    """Data e hora do plano como se lê: 30/12/2026 às 15:00."""
    return re.sub(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}))?",
                  lambda m: f"{m[3]}/{m[2]}/{m[1]}" + (f" às {m[4]}" if m[4] else ""), str(valor))


def _segredo(texto: str) -> bool:
    return sensivel(_DATA.sub(" ", texto))


_ACENTOS = {"concluida": "concluída", "execucao": "execução", "autorizacao": "autorização",
            "aprovacao": "aprovação"}


def nome_de(valor) -> str:
    """Como se diz e se lê um estado."""
    return " ".join(_ACENTOS.get(p, p) for p in valor.value.split("_"))


@dataclass
class Passo:
    numero: int
    ferramenta: str
    parametros: dict
    porque: str = ""
    depende: list = field(default_factory=list)
    estado: Estado = Estado.PLANEJADA
    operacao: str = ""  # liga o passo ao histórico de autorizações
    resultado: str = ""
    verificado: bool | None = None  # evidência: o efeito foi conferido?
    tentado: bool = False  # já pode ter tido efeito: conferir antes de repetir


@dataclass
class Tarefa:
    id: str
    objetivo: str
    passos: list
    permissoes: list = field(default_factory=list)
    situacao: Situacao = Situacao.PLANEJADA
    criada: str = ""
    aprovada: bool = False
    rotina: str = ""  # "HH:MM" quando o dono autorizou repetir todo dia
    ultima_rodada: str = ""
    historico: list = field(default_factory=list)


class Gerente:
    def __init__(self, arquivo: Path, catalogo, servicos, seguranca):
        self.arquivo, self.catalogo, self.seguranca = Path(arquivo), catalogo, seguranca
        self.servicos = servicos  # () -> o mesmo objeto que a conversa entrega às ferramentas
        self.avisar = lambda texto: None
        self._trava = threading.RLock()
        self._rodando, self._pedido = "", ""
        self._parar = threading.Event()
        self._fio = None
        self._tarefas: list[Tarefa] = []
        self._carregar()

    @property
    def rodando(self) -> str:
        """Identificador da tarefa em execução agora; vazio se nenhuma."""
        return self._rodando

    # arquivo: é o ponto de recuperação, gravado antes e depois de cada passo

    def _carregar(self):
        if not self.arquivo.exists():
            return
        try:
            for d in json.loads(self.arquivo.read_text(encoding="utf-8"))["tarefas"]:
                passos = [Passo(**{**p, "estado": Estado(p["estado"])}) for p in d["passos"]]
                t = Tarefa(**{**d, "passos": passos, "situacao": Situacao(d["situacao"])})
                for p in t.passos:
                    if p.estado == Estado.EXECUTANDO:
                        p.estado, p.tentado = Estado.INDETERMINADA, True
                if t.situacao == Situacao.CANCELANDO:
                    t.situacao = Situacao.CANCELADA
                elif t.situacao in (Situacao.EXECUTANDO, Situacao.AGUARDANDO):
                    t.situacao = Situacao.PAUSADA  # nada recomeça sozinho
                self._tarefas.append(t)
        except (OSError, ValueError, KeyError, TypeError) as erro:
            log.error("tarefas ilegíveis: %s", registro.resumo(erro))
            self._tarefas = []
            try:
                os.replace(self.arquivo, self.arquivo.with_suffix(".estragado"))
            except OSError:
                pass

    def _gravar(self):
        with self._trava:
            sobra = len(self._tarefas) - MAXIMO_TAREFAS
            for t in [t for t in self._tarefas if not t.rotina and t.id != self._rodando][:max(sobra, 0)]:
                self._tarefas.remove(t)
            try:
                gravar_json(self.arquivo, {"tarefas": [asdict(t) for t in self._tarefas]})
            except OSError as erro:
                log.error("tarefas não gravadas: %s", registro.resumo(erro))

    def _marcar(self, t: Tarefa, situacao: Situacao):
        t.situacao = situacao
        t.historico.append([datetime.now().isoformat(timespec="seconds"), nome_de(situacao)])
        del t.historico[:-50]
        self._gravar()

    # plano

    def criar(self, objetivo: str, plano: list) -> Tarefa:
        """Recusa o plano inteiro se um passo não serve."""
        objetivo = " ".join(str(objetivo).split())[:500]
        if not objetivo or _segredo(objetivo):
            raise ValueError("o objetivo está vazio ou tem um dado sensível, que eu não guardo")
        if not isinstance(plano, list) or not 1 <= len(plano) <= MAXIMO_PASSOS:
            raise ValueError(f"o plano precisa ter de 1 a {MAXIMO_PASSOS} passos")
        passos, permissoes = [], set()
        for numero, bruto in enumerate(plano, 1):
            if not isinstance(bruto, dict):
                raise ValueError("passo em formato errado")
            f = self.catalogo.obter(str(bruto.get("ferramenta")))
            if f is None or "texto" not in f.canais:
                raise ValueError("o plano pede uma função que não existe")
            if f.exige_no_pedido not in objetivo.casefold():
                raise ValueError(f.recusa_sem_pedido)
            args = bruto.get("parametros") or {}
            if not isinstance(args, dict):
                raise ValueError("parâmetros em formato errado")
            # quem confirma é o dono, na tela: o modelo não confirma por ele
            args = validar(f, {k: v for k, v in args.items() if k != "confirmado"})
            if any(_segredo(str(v)) for v in args.values()):
                raise ValueError("há um dado sensível no plano, que eu não guardo")
            depende = bruto.get("depende") or []
            if not isinstance(depende, list) or not all(isinstance(d, int) and 0 < d < numero for d in depende):
                raise ValueError("dependência impossível")
            porque = " ".join(str(bruto.get("porque") or "").split())[:200]
            passos.append(Passo(numero, f.nome, args, "" if _segredo(porque) else porque, depende))
            permissoes.update(p for p in f.permissoes if p not in PROPRIAS)
        t = Tarefa(uuid.uuid4().hex[:8], objetivo, passos, sorted(permissoes),
                   criada=datetime.now().isoformat(timespec="seconds"))
        with self._trava:
            self._tarefas.append(t)
            self._marcar(t, Situacao.PLANEJADA)
        return t

    def planejar(self, objetivo: str, ia, agora: str = "") -> Tarefa:
        linhas = []
        for f in self.catalogo.listar(canal="texto"):
            if self.catalogo.disponivel(f, Contexto(self.servicos())):
                parametros = "; ".join(f"{p.nome}: {p.descricao}" for p in f.parametros if p.nome != "confirmado")
                linhas.append(f"- {f.nome}: {f.descricao}. Parâmetros: {parametros or 'nenhum'}")
        sistema = PLANEJADOR.format(agora=agora, ferramentas="\n".join(linhas), maximo=MAXIMO_PASSOS)
        texto = ia.perguntar([{"role": "system", "content": sistema}, {"role": "user", "content": objetivo}]).texto
        try:
            dados, _ = json.JSONDecoder(strict=False).raw_decode(texto[texto.index("{"):])
            passos = dados["passos"]
        except (ValueError, KeyError, TypeError):
            raise ValueError("o plano veio em um formato que não entendi") from None
        if not passos:
            raise ValueError(str(dados.get("resposta") or "não há como fazer isso com o que sei fazer")[:300])
        cancelamento.conferir()
        return self.criar(objetivo, passos)

    # consulta

    def listar(self) -> list[Tarefa]:
        with self._trava:
            return list(self._tarefas)

    def obter(self, ident: str) -> Tarefa | None:
        return next((t for t in self.listar() if t.id == ident), None)

    def atual(self) -> Tarefa | None:
        """A que está rodando; senão a última por terminar; senão a última."""
        tarefas = self.listar()
        rodando = self.obter(self._rodando)
        abertas = [t for t in tarefas if t.situacao not in _ENCERRADAS]
        return rodando or (abertas[-1] if abertas else tarefas[-1] if tarefas else None)

    def progresso(self, ident: str) -> str:
        t = self.obter(ident)
        feitos = sum(p.estado == Estado.CONCLUIDA for p in t.passos)
        texto = f"Tarefa “{t.objetivo}”: {nome_de(t.situacao)}, {feitos} de {len(t.passos)} passos concluídos."
        agora = next((p for p in t.passos if p.estado == Estado.EXECUTANDO), None)
        falta = [str(p.numero) for p in t.passos if p.estado != Estado.CONCLUIDA]
        if agora:
            texto += f" Agora: passo {agora.numero}, {self._descrever(agora)}."
        elif falta and t.situacao not in _ENCERRADAS:
            texto += f" Falta: passo {', '.join(falta)}."
        return texto

    def _descrever(self, p: Passo) -> str:
        f = self.catalogo.obter(p.ferramenta)
        detalhe = ", ".join(_falado(v) for v in p.parametros.values() if str(v))
        return (f.descricao if f else p.ferramenta) + (f" ({detalhe})" if detalhe else "")

    def resumo_do_plano(self, t: Tarefa) -> str:
        return "\n".join(f"{p.numero}. {self._descrever(p)}" + (f": {p.porque}" if p.porque else "")
                         for p in t.passos)

    def explicar(self, ident: str) -> str:
        t = self.obter(ident)
        linhas = [self.progresso(ident)]
        for p in t.passos:
            linha = f"{p.numero}. {self._descrever(p)} [{nome_de(p.estado)}]"
            if p.porque:
                linha += f"\n   Por quê: {p.porque}"
            if p.depende:
                linha += f"\n   Depende de: {', '.join(map(str, p.depende))}"
            if p.resultado:
                evidencia = {True: " (conferido)", False: " (não confirmado)", None: ""}[p.verificado]
                linha += f"\n   Resultado{evidencia}: {p.resultado}"
            linhas.append(linha)
        if t.permissoes:
            linhas.append(f"Permissões envolvidas: {', '.join(t.permissoes)}")
        return "\n\n".join(linhas)

    # controle

    def iniciar(self, ident: str, sem_perguntar: bool = False) -> bool:
        """Em outro fio. Uma tarefa por vez, para os efeitos não se atropelarem."""
        t = self._reservar(ident)
        if t is None:
            return False
        self._fio = threading.Thread(target=self._rodar, args=(t, sem_perguntar), daemon=True)
        self._fio.start()
        return True

    def continuar(self, ident: str) -> str:
        """Pela tela ou pela conversa: começa e diz o que houve."""
        if self.seguranca.nivel == Nivel.CONSULTIVO:
            return "Estou no modo consultivo, que não executa. Dá para mudar em Configurações, Permissões."
        if self.iniciar(ident):
            return "Retomando a tarefa."
        if self._rodando and self._rodando != ident:
            return "Há outra tarefa em andamento."
        return self.progresso(ident)

    def executar(self, ident: str) -> Tarefa:
        t = self._reservar(ident)
        if t is not None:
            self._rodar(t, False)
        return self.obter(ident)

    def aguardar(self, segundos: float):
        if self._fio:
            self._fio.join(segundos)

    def _reservar(self, ident: str) -> Tarefa | None:
        with self._trava:
            t = self.obter(ident)
            if t is None or self._rodando or t.situacao in _ENCERRADAS:
                return None
            self._rodando, self._pedido = ident, ""
            self._parar = threading.Event()
            return t

    def pausar(self, ident: str) -> str:
        with self._trava:
            t = self.obter(ident)
            if ident == self._rodando and t.situacao != Situacao.CANCELANDO:
                self._pedido = "pausar"
                return "Vou pausar depois do passo em andamento."
            if t.situacao == Situacao.PLANEJADA:
                self._marcar(t, Situacao.PAUSADA)
                return "Pausada."
            return f"Essa tarefa está {nome_de(t.situacao)}."

    def interromper(self, ident: str) -> str:
        """Para já o que aceitar parar; a tarefa pode ser retomada."""
        with self._trava:
            if ident != self._rodando:
                return self.pausar(ident)
            self._pedido = "interromper"
            self._parar.set()
            return "Pedi para interromper. Se o passo em andamento não puder parar, ele vai terminar antes."

    def cancelar(self, ident: str) -> str:
        with self._trava:
            t = self.obter(ident)
            if ident == self._rodando:
                self._pedido = "cancelar"
                self._parar.set()
                passo = next((p for p in t.passos if p.estado == Estado.EXECUTANDO), None)
                self._marcar(t, Situacao.CANCELANDO)
                if not passo:
                    return "Cancelando."
                return (f"Não começo mais nada. O passo {passo.numero} ainda está em andamento e pode não dar "
                        "para parar; aviso quando a tarefa encerrar.")
            if t.situacao in _ENCERRADAS:
                return f"Essa tarefa já está {nome_de(t.situacao)}."
            self._cancelar_pendentes(t)
            self._marcar(t, Situacao.CANCELADA)
            self.seguranca.encerrar_tarefa(t.id)
            return "Tarefa cancelada."

    def resolver(self, ident: str, numero: int, feito: bool):
        """O dono diz o que houve num passo que não dá para conferir."""
        with self._trava:
            p = self.obter(ident).passos[numero - 1]
            if p.estado != Estado.INDETERMINADA:
                return
            if feito:
                p.estado, p.resultado = Estado.CONCLUIDA, "Marcado como feito por você."
            else:
                p.estado, p.tentado = Estado.PLANEJADA, False
            self._gravar()

    @staticmethod
    def _cancelar_pendentes(t: Tarefa):
        for p in t.passos:
            if p.estado == Estado.PLANEJADA:
                p.estado = Estado.CANCELADA

    # execução

    def _rodar(self, t: Tarefa, sem_perguntar: bool):
        cancelamento.usar(self._parar)
        try:
            with self.seguranca.na_tarefa(t.id, sem_perguntar):
                self._passos(t, sem_perguntar)
        except Exception as erro:  # noqa: BLE001 - tarefa não pode ficar presa como "em execução"
            log.error("tarefa quebrou: %s", registro.resumo(erro))
            for p in t.passos:
                if p.estado == Estado.EXECUTANDO:
                    p.estado = Estado.INDETERMINADA
            self._marcar(t, Situacao.PAUSADA)
        finally:
            cancelamento.usar(threading.Event())
            with self._trava:
                self._rodando = ""
            self._gravar()
            if t.situacao != Situacao.PAUSADA:
                self.seguranca.encerrar_tarefa(t.id)
        ver = " Os resultados estão em Tarefas." if any(p.resultado for p in t.passos) else ""
        self.avisar(self.progresso(t.id) + ver)

    def _aprovado(self, t: Tarefa) -> bool:
        if t.aprovada or self.seguranca.nivel >= Nivel.AUTONOMO:
            return True
        self._marcar(t, Situacao.AGUARDANDO)
        altos = [self.catalogo.obter(p.ferramenta) for p in t.passos]
        pedido = Pedido(
            permissao="", rotulo="Aprovar o plano da tarefa", ferramenta="tarefa", finalidade=t.objetivo,
            pasta="", operacao="\n" + self.resumo_do_plano(t),
            risco=f"R{max(f.risco.value for f in altos if f)}",
            riscos="Cada passo ainda respeita as permissões. O que já for feito não é desfeito se você cancelar.",
            respostas=(Resposta.ESTA_VEZ, Resposta.NEGAR))
        t.aprovada = self.seguranca.confirmar(pedido)
        return t.aprovada

    def _passos(self, t: Tarefa, sem_perguntar: bool):
        if self.seguranca.nivel == Nivel.CONSULTIVO:
            return
        duvida = False
        try:
            if not sem_perguntar and not self._aprovado(t):
                self._cancelar_pendentes(t)
                return self._marcar(t, Situacao.CANCELADA)
            if not self._pedido:
                self._marcar(t, Situacao.EXECUTANDO)
            for p in t.passos:
                if p.estado == Estado.CONCLUIDA:
                    continue
                if self._pedido:
                    break
                if any(t.passos[d - 1].estado != Estado.CONCLUIDA for d in p.depende):
                    p.estado, p.resultado = Estado.BLOQUEADA, "Dependia de um passo que não deu certo."
                    continue
                if not self._passo(t, p):
                    duvida = True
                    break
        except cancelamento.Cancelada:
            pass
        self._fechar(t, duvida)

    def _passo(self, t: Tarefa, p: Passo) -> bool:
        """False quando não dá para saber se já foi feito: quem decide é o dono."""
        f = self.catalogo.obter(p.ferramenta)
        contexto = Contexto(self.servicos(), "texto", pedido=t.objetivo)
        if f and p.tentado and f.altera:
            ja = self._verificar(f, contexto, p)
            if ja:
                p.estado, p.verificado, p.resultado = Estado.CONCLUIDA, True, "Já estava feito; não repeti."
                self._gravar()
                return True
            if ja is None and p.estado == Estado.INDETERMINADA:
                self.avisar(f"Não sei se o passo {p.numero} chegou a ser feito. Diga em Tarefas se foi.")
                return False
        p.estado, p.tentado = Estado.EXECUTANDO, True
        self._gravar()
        try:
            r = self.catalogo.executar(p.ferramenta, dict(p.parametros), contexto)
        except cancelamento.Cancelada:  # só atravessa onde ainda não houve efeito
            p.estado, p.tentado = Estado.CANCELADA, False
            self._gravar()
            raise
        p.operacao, p.estado, p.resultado = r.operacao, r.estado, r.texto[:MAXIMO_RESULTADO]
        if _segredo(p.resultado):
            p.resultado = "(resultado não guardado: tem um dado sensível)"
        if r.ok and f.verificar:
            p.verificado = self._verificar(f, contexto, p)
            if p.verificado is False:
                p.estado = Estado.FALHOU
        self._gravar()
        return True

    @staticmethod
    def _verificar(f, contexto, p: Passo):
        if not f.verificar:
            return None
        try:
            return f.verificar(contexto, dict(p.parametros))
        except Exception as erro:  # noqa: BLE001 - sem conferência, fica a dúvida
            log.warning("conferência falhou: %s", registro.resumo(erro))
            return None

    def _fechar(self, t: Tarefa, duvida: bool):
        feitos = sum(p.estado == Estado.CONCLUIDA for p in t.passos)
        parado = self._pedido and feitos < len(t.passos)
        if self._pedido == "cancelar":
            self._cancelar_pendentes(t)
            self._marcar(t, Situacao.CANCELADA)
        elif parado or duvida:
            self._marcar(t, Situacao.PAUSADA)
        elif feitos == len(t.passos):
            self._marcar(t, Situacao.CONCLUIDA)
        else:
            self._marcar(t, Situacao.PARCIAL if feitos else Situacao.FALHOU)

    # rotinas: uma tarefa que já deu certo, repetida todo dia a pedido do dono

    def tornar_rotina(self, ident: str, hora: str):
        t = self.obter(ident)
        if t.situacao != Situacao.CONCLUIDA:
            raise ValueError("só uma tarefa concluída vira rotina")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora or ""):
            raise ValueError("escreva o horário como 08:00")
        if any(self.catalogo.obter(p.ferramenta).risco.value >= Risco.ALTO.value for p in t.passos):
            raise ValueError("ação de risco alto não entra em rotina")
        t.rotina, t.ultima_rodada = hora, ""
        self._gravar()

    def remover_rotina(self, ident: str):
        self.obter(ident).rotina = ""
        self._gravar()

    def rodar_rotinas(self, agora: datetime | None = None) -> list[str]:
        """Chamada de tempos em tempos pela tela. Devolve as tarefas que começaram."""
        agora = agora or datetime.now()
        if self.seguranca.nivel < Nivel.PROATIVO:
            return []
        for r in [t for t in self.listar() if t.rotina]:
            hora = datetime.combine(agora.date(), datetime.strptime(r.rotina, "%H:%M").time())
            hoje = agora.date().isoformat()
            if r.ultima_rodada == hoje or not timedelta() <= agora - hora <= TOLERANCIA_ROTINA or self._rodando:
                continue
            r.ultima_rodada = hoje
            copia = self.criar(r.objetivo, [{"ferramenta": p.ferramenta, "parametros": dict(p.parametros),
                                             "porque": p.porque, "depende": list(p.depende)} for p in r.passos])
            copia.aprovada = True
            self.iniciar(copia.id, sem_perguntar=True)
            return [copia.id]
        return []

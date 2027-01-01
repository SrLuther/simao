"""Quem pode fazer o quê (etapa 2B.1). Só o dono muda isto, pela tela: nenhuma ferramenta nem modelo.

Sem tela para perguntar, o que precisaria de autorização é negado.
"""
import contextlib
import json
import logging
import os
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, IntEnum
from pathlib import Path

from .. import cancelamento, registro
from ..configuracao import gravar_json
from .contrato import Risco

log = logging.getLogger(__name__)
MAXIMO_HISTORICO = 200


class Modo(str, Enum):
    PERMITIR = "permitir"
    PERGUNTAR = "perguntar"
    NEGAR = "negar"


class Nivel(IntEnum):
    """Quanto o Simão pode fazer por conta própria. Nenhum nível passa por cima das permissões."""
    CONSULTIVO = 1  # só responde, pesquisa e sugere
    ASSISTIDO = 2  # pergunta antes de cada ação com efeito
    OPERACIONAL = 3  # faz o que está autorizado; plano de tarefa passa por aprovação
    PROATIVO = 4  # como o 3, e roda as rotinas que o dono autorizou
    AUTONOMO = 5  # roda o plano de uma tarefa sem aprovação prévia


class Resposta(str, Enum):
    ESTA_VEZ = "esta_vez"
    SESSAO = "sessao"
    TAREFA = "tarefa"  # hoje, o pedido em andamento
    SEMPRE = "sempre"
    NEGAR = "negar"
    NEGAR_SEMPRE = "negar_sempre"


class Estado(str, Enum):
    SOLICITADA = "solicitada"
    PLANEJADA = "planejada"  # planejada e parcial são das tarefas (2B.2)
    AGUARDANDO = "aguardando_autorizacao"
    AUTORIZADA = "autorizada"
    EXECUTANDO = "em_execucao"
    CONCLUIDA = "concluida"
    PARCIAL = "parcialmente_concluida"
    CANCELADA = "cancelada"
    BLOQUEADA = "bloqueada"
    FALHOU = "falhou"
    INDETERMINADA = "indeterminada"


CENTRAIS = {
    "ler_arquivos": "Ler arquivos e abrir pastas",
    "criar_arquivos": "Criar arquivos",
    "alterar_arquivos": "Alterar arquivos",
    "excluir_arquivos": "Apagar arquivos",
    "mover_arquivos": "Mover arquivos",
    "executar_programas": "Abrir programas",
    "executar_comandos": "Executar comandos",
    "internet": "Consultar a internet (notícias, previsão, Wikipédia, Google)",
    "servidores": "Acesso remoto a este computador",
    "captura_tela": "Capturar a tela (página do navegador e região marcada no overlay)",
    "microfone": "Usar o microfone",
    "area_transferencia": "Usar a área de transferência",
    "instalar_modulos": "Instalar módulos",
    "alterar_configuracoes": "Alterar configurações (como você quer ser chamado)",
}
DE_PASTA = ("ler_arquivos", "criar_arquivos", "alterar_arquivos", "excluir_arquivos", "mover_arquivos")
SEM_PERGUNTA = ("microfone", "captura_tela")  # valem a qualquer momento: ou permite, ou nega
# o que é do próprio Simão (agenda, memória...) ou só reduz a exposição; o dono bloqueia por ferramenta
PROPRIAS = ("agenda.ler", "agenda.escrever", "memoria.gravar", "ia.consultar", "navegador.ler", "remoto.desligar")
SEMPRE_PERMITIDAS = ("desligar_acesso_remoto",)  # fechar a porta nunca é bloqueado
# o que o Simão já fazia continua; o que ainda não tem uso nasce negado
PADROES = {nome: Modo.NEGAR for nome in CENTRAIS} | {
    "ler_arquivos": Modo.PERGUNTAR,  # as pastas pessoais já são liberadas
    "executar_programas": Modo.PERMITIR, "internet": Modo.PERMITIR, "servidores": Modo.PERMITIR,
    "captura_tela": Modo.PERMITIR, "microfone": Modo.PERMITIR, "alterar_configuracoes": Modo.PERMITIR,
}
_PESSOAIS = ("Downloads", "Documents", "Desktop", "Pictures", "Music", "Videos")


@dataclass(frozen=True)
class Pedido:
    """O que o dono vê antes de decidir. Nada aqui vem de texto escrito pelo modelo, só a pasta real."""
    permissao: str  # "" quando é só a confirmação de um risco alto
    rotulo: str
    ferramenta: str
    finalidade: str
    pasta: str
    operacao: str
    risco: str
    riscos: str
    respostas: tuple


class Negada(Exception):
    def __init__(self, motivo: str, estado: Estado = Estado.BLOQUEADA):
        super().__init__(motivo)
        self.estado = estado


def _real(caminho) -> str:
    """O destino de verdade: resolve "..", atalhos simbólicos e pontos de junção."""
    return os.path.realpath(os.path.abspath(str(caminho)))


def _dentro(caminho: str, pasta: str) -> bool:
    caminho, pasta = os.path.normcase(caminho), os.path.normcase(pasta).rstrip("\\/")
    return caminho.rstrip("\\/") == pasta or caminho.startswith(pasta + os.sep)


def _pessoais() -> list[Path]:
    casa = Path.home()
    return [base / nome for base in (casa, casa / "OneDrive") for nome in _PESSOAIS]


class Seguranca:
    def __init__(self, arquivo: Path | None = None, perguntar: Callable | None = None, pastas_conhecidas=None):
        self.arquivo = Path(arquivo) if arquivo else None
        self.perguntar = perguntar  # (Pedido) -> Resposta
        self._conhecidas = pastas_conhecidas
        self._trava = threading.RLock()
        self._sessao: set = set()
        self._tarefa: dict[str, set] = {}  # por tarefa; "" é o pedido em andamento na conversa
        self._local = threading.local()  # em que tarefa esta thread está
        self._nivel = Nivel.OPERACIONAL
        self._mudou = []
        self._modos, self._pastas, self._bloqueadas, self._historico = dict(PADROES), [], set(), []
        self.corrompido = False
        self._carregar()

    # arquivo

    def _carregar(self):
        if not self.arquivo or not self.arquivo.exists():
            return
        try:
            dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
            if dados.get("corrompido"):
                raise ValueError("marcado")
            self._nivel = Nivel(dados.get("nivel", Nivel.OPERACIONAL))
            for nome, modo in dict(dados.get("modos", {})).items():
                if nome in CENTRAIS:
                    valido = modo in [m.value for m in Modo]
                    self._modos[nome] = Modo(modo) if valido else Modo.NEGAR
            self._pastas = [(str(r["permissao"]), str(r["pasta"]), r["permitir"] is True)
                            for r in dados.get("pastas", [])]
            self._bloqueadas = {str(n) for n in dados.get("ferramentas_bloqueadas", [])}
            self._historico = list(dados.get("historico", []))[-MAXIMO_HISTORICO:]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as erro:
            # sem saber o que o dono tinha negado, o padrão poderia reabrir: fecha tudo
            log.error("permissões ilegíveis: %s", registro.resumo(erro))
            self.corrompido = True
            self._nivel = Nivel.CONSULTIVO
            self._modos = {nome: Modo.NEGAR for nome in CENTRAIS}
            self._pastas, self._bloqueadas, self._historico = [], set(), []

    def _gravar(self):
        if not self.arquivo:
            return
        try:
            gravar_json(self.arquivo, {
                "corrompido": self.corrompido,
                "nivel": int(self._nivel),
                "modos": {n: m.value for n, m in self._modos.items()},
                "pastas": [{"permissao": p, "pasta": d, "permitir": v} for p, d, v in self._pastas],
                "ferramentas_bloqueadas": sorted(self._bloqueadas),
                "historico": self._historico})
        except OSError as erro:
            log.error("permissões não gravadas: %s", registro.resumo(erro))

    # o que a tela consulta e muda

    def observar_mudanca(self, funcao):
        self._mudou.append(funcao)

    def _salvar_mudanca(self):
        self._gravar()
        for funcao in list(self._mudou):
            funcao()

    def modo(self, permissao: str) -> Modo:
        return self._modos.get(permissao, Modo.NEGAR)

    def definir_modo(self, permissao: str, modo: Modo):
        if permissao not in CENTRAIS:
            raise ValueError(permissao)
        with self._trava:
            self._modos[permissao] = Modo(modo)
            self._esquecer(permissao)
            self._salvar_mudanca()

    def _esquecer(self, permissao: str):
        for dadas in (self._sessao, *self._tarefa.values()):
            dadas.difference_update({d for d in dadas if d[0] == permissao})

    @property
    def nivel(self) -> Nivel:
        return self._nivel

    def definir_nivel(self, nivel: Nivel):
        with self._trava:
            self._nivel = Nivel(nivel)
            self._salvar_mudanca()

    @property
    def tarefa_atual(self) -> str:
        return getattr(self._local, "tarefa", "")

    @contextlib.contextmanager
    def na_tarefa(self, ident: str, sem_perguntar: bool = False):
        """O que rodar nesta thread é desta tarefa. Rotina roda sem poder abrir pergunta."""
        antes = self.tarefa_atual, getattr(self._local, "calado", False)
        self._local.tarefa, self._local.calado = ident, sem_perguntar
        try:
            yield
        finally:
            self._local.tarefa, self._local.calado = antes

    def encerrar_tarefa(self, ident: str):
        with self._trava:
            self._tarefa.pop(ident, None)

    def _pode_perguntar(self) -> bool:
        return self.perguntar is not None and not getattr(self._local, "calado", False)

    def confirmar(self, pedido: Pedido) -> bool:
        """Um sim ou não do dono: plano de tarefa e autorização de módulo."""
        if not self._pode_perguntar():
            return False
        with cancelamento.esperando_a_pessoa():
            resposta = self.perguntar(pedido)
        cancelamento.conferir()
        return resposta == Resposta.ESTA_VEZ

    def regras_de_pasta(self) -> list[tuple]:
        return list(self._pastas)

    def definir_pasta(self, permissao: str, pasta, permitir: bool):
        with self._trava:
            alvo = _real(pasta)
            self._pastas = [r for r in self._pastas if r[:2] != (permissao, alvo)] + [(permissao, alvo, permitir)]
            self._esquecer(permissao)
            self._salvar_mudanca()

    def remover_pasta(self, permissao: str, pasta: str):
        with self._trava:
            self._pastas = [r for r in self._pastas if r[:2] != (permissao, pasta)]
            self._esquecer(permissao)
            self._salvar_mudanca()

    def bloquear_ferramenta(self, nome: str, bloqueada: bool):
        with self._trava:
            (self._bloqueadas.add if bloqueada else self._bloqueadas.discard)(nome)
            self._salvar_mudanca()

    def bloqueada(self, nome: str) -> bool:
        return nome in self._bloqueadas and nome not in SEMPRE_PERMITIDAS

    def restaurar(self):
        """Volta ao padrão. O histórico fica."""
        with self._trava:
            self._modos, self._pastas, self._bloqueadas = dict(PADROES), [], set()
            self.corrompido = False
            self._nivel = Nivel.OPERACIONAL
            self._sessao.clear()
            self._tarefa.clear()
            self._salvar_mudanca()

    def historico(self) -> list[dict]:
        return [dict(i) for i in self._historico]

    def nova_tarefa(self):
        """Novo pedido na conversa; as tarefas em andamento mantêm o que receberam."""
        self.encerrar_tarefa("")

    def permitido(self, permissao: str) -> bool:
        """Sem perguntar: já vale agora?"""
        with self._trava:
            modo = self.modo(permissao)
            return modo == Modo.PERMITIR or (modo == Modo.PERGUNTAR and self._dada(permissao, ""))

    def anotar(self, ferramenta: str, operacao: str, risco: Risco, estado: Estado, permissao: str = "",
               pasta: str = "", decisao: str = "", duracao_ms: int = 0, erro: str = ""):
        """Só metadados: nunca os parâmetros nem o resultado."""
        with self._trava:
            self._historico.append({
                "data": datetime.now().isoformat(timespec="seconds"), "operacao": operacao,
                "ferramenta": ferramenta, "risco": f"R{risco.value}", "permissao": permissao, "pasta": pasta,
                "decisao": decisao, "estado": estado.value, "duracao_ms": duracao_ms,
                "tarefa": self.tarefa_atual, "erro": erro})
            del self._historico[:-MAXIMO_HISTORICO]
            self._gravar()

    # a decisão

    def _dada(self, permissao: str, pasta: str) -> bool:
        for p, d in self._sessao | self._tarefa.get(self.tarefa_atual, set()):
            if p == permissao and (_dentro(pasta, d) if pasta else not d):
                return True
        return False

    def autorizar(self, f, args: dict, operacao: str = "", nota: dict | None = None):
        """Levanta Negada se não pode. Anota em "nota" o que pesou, também quando recusa."""
        operacao = operacao or uuid.uuid4().hex[:8]
        nota = {} if nota is None else nota
        if f.nome in SEMPRE_PERMITIDAS:
            return
        if self.bloqueada(f.nome):
            raise Negada("Essa ferramenta está desativada em Configurações, Permissões.")
        if f.risco == Risco.R4:
            raise Negada("Essa operação é de risco crítico e fica bloqueada.")
        efeito = f.altera and not f.interna
        if efeito and self.nivel == Nivel.CONSULTIVO:
            raise Negada("Estou no modo consultivo: respondo e sugiro, mas não executo. "
                         "Dá para mudar em Configurações, Permissões.")
        perguntou = False
        for permissao in f.permissoes:
            if permissao in PROPRIAS:
                continue
            perguntou |= self._uma(f, permissao, args, operacao, nota)
        assistido = efeito and self.nivel == Nivel.ASSISTIDO
        if not perguntou and (assistido or (f.risco == Risco.ALTO and not f.confirmacao)):
            self._perguntar(f, operacao, "", "", (Resposta.ESTA_VEZ, Resposta.NEGAR), nota)

    def _uma(self, f, permissao: str, args: dict, operacao: str, nota: dict) -> bool:
        """True se o dono precisou responder."""
        rotulo = CENTRAIS.get(permissao)
        if "pasta" not in nota:  # a permissão de pasta, quando há, é a que fica no histórico
            nota["permissao"] = permissao
        if rotulo is None or self.modo(permissao) == Modo.NEGAR:
            raise Negada(f"Não tenho permissão para isso. Está negado: {rotulo or permissao}. "
                         "Dá para mudar em Configurações, Permissões.")
        pasta, liberado = "", self.modo(permissao) == Modo.PERMITIR
        if permissao in DE_PASTA:
            alvo = f.alvo(args.get(f.alvo_param, "")) if f.alvo else None
            if alvo is None:
                if permissao == "ler_arquivos" and f.alvo:
                    return False  # não há o que ler: a própria ação responde que não achou
                raise Negada("Não sei em qual pasta isso mexeria, então não fiz.")
            pasta = nota["pasta"] = _real(alvo)
            nota["permissao"] = permissao
            if os.path.normcase(pasta) != os.path.normcase(os.path.abspath(str(alvo))):
                args[f.alvo_param] = pasta  # passou por um atalho: age no destino conferido
            if pasta.startswith("\\\\"):
                raise Negada("Pastas de rede ficam bloqueadas.")
            regras = [v for p, d, v in self._pastas if p == permissao and _dentro(pasta, d)]
            if False in regras:
                raise Negada("Você negou o acesso a essa pasta. Dá para mudar em Configurações, Permissões.")
            if not liberado and permissao == "ler_arquivos":
                conhecidas = _pessoais() if self._conhecidas is None else self._conhecidas
                liberado = any(_dentro(pasta, _real(c)) for c in conhecidas)
            liberado = liberado or True in regras
        precisa_confirmar = f.risco == Risco.ALTO and not f.confirmacao
        if not precisa_confirmar and (liberado or self._dada(permissao, pasta)):
            return False
        respostas = (Resposta.ESTA_VEZ, Resposta.NEGAR) if precisa_confirmar else tuple(Resposta)
        nota["permissao"] = permissao
        self._perguntar(f, operacao, permissao, pasta, respostas, nota)
        return True

    def _perguntar(self, f, operacao: str, permissao: str, pasta: str, respostas: tuple, nota: dict):
        if not self._pode_perguntar():
            raise Negada("Preciso da sua autorização para isso, e não há onde perguntar agora.")
        sem_permissao = "Confirmar operação de risco alto" if f.risco == Risco.ALTO else "Confirmar antes de executar"
        pedido = Pedido(
            permissao=permissao, rotulo=CENTRAIS.get(permissao, sem_permissao),
            ferramenta=f.nome, finalidade=f.descricao, pasta=pasta,
            operacao=f.impacto or ("Altera algo neste computador." if f.altera else "Consulta, sem alterar."),
            risco=f"R{f.risco.value}",
            riscos=f.riscos or "Vale para a pasta mostrada e as subpastas dela.", respostas=respostas)
        self.anotar(f.nome, operacao, f.risco, Estado.AGUARDANDO, permissao, pasta)
        with cancelamento.esperando_a_pessoa():
            resposta = self.perguntar(pedido)
        cancelamento.conferir()  # enquanto a pergunta estava aberta, podem ter desistido
        if resposta not in respostas:
            resposta = Resposta.NEGAR
        nota["decisao"] = resposta.value
        with self._trava:
            if permissao and self.modo(permissao) == Modo.NEGAR:  # revogada com a pergunta aberta
                raise Negada("Essa permissão foi retirada, então não fiz.")
            if resposta == Resposta.NEGAR:
                raise Negada("Tudo bem, não fiz: sem a sua autorização.", Estado.CANCELADA)
            if resposta == Resposta.NEGAR_SEMPRE:
                if pasta:
                    self.definir_pasta(permissao, pasta, False)
                else:
                    self.definir_modo(permissao, Modo.NEGAR)
                raise Negada("Tudo bem, não fiz e não vou perguntar de novo.", Estado.CANCELADA)
            if resposta == Resposta.SEMPRE:
                if pasta:
                    self.definir_pasta(permissao, pasta, True)
                else:
                    self.definir_modo(permissao, Modo.PERMITIR)
            elif resposta == Resposta.SESSAO:
                self._sessao.add((permissao, pasta))
            elif resposta == Resposta.TAREFA:
                self._tarefa.setdefault(self.tarefa_atual, set()).add((permissao, pasta))

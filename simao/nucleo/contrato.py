"""O contrato de uma ferramenta. Não conhece provedor de IA nem tela."""
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

TIPOS = ("texto", "inteiro", "numero", "booleano")
CANCELAMENTOS = ("antes_do_efeito", "descarta_resultado", "nao")
CANAIS = ("texto", "voz")


class Risco(Enum):
    R0 = 0  # informativo, sem efeito externo
    BAIXO = 1  # R1: roda dentro das permissões
    MEDIO = 2  # R2: mexe no computador ou em dado da pessoa, dá para desfazer
    ALTO = 3  # R3: abre o computador para fora ou apaga algo; exige confirmação
    R4 = 4  # crítico: bloqueado


class ErroRegistro(ValueError):
    pass


@dataclass(frozen=True)
class Parametro:
    nome: str
    descricao: str
    tipo: str = "texto"
    obrigatorio: bool = False
    maximo: int = 20_000  # caracteres


@dataclass
class Resultado:
    texto: str = ""
    ok: bool = True
    codigo: str = ""  # quando não ok: inexistente, parametros, negada, fonte, ia ou falha
    itens: tuple = ()  # links para mostrar na tela
    de_fora: bool = False  # leva texto da internet: é informação, nunca ordem
    imagem: bytes | None = None
    provedor: str = ""
    erro: Exception | None = None
    operacao: str = ""  # identificador que liga a resposta ao histórico
    estado: object = None  # seguranca.Estado


@dataclass
class Contexto:
    servicos: object  # hoje, a Conversa: config, ia, fontes, pagina, memoria, agenda, remoto
    canal: str = "texto"
    pedido: str = ""  # o que a pessoa escreveu (só no texto)
    historico: tuple = ()


@dataclass(frozen=True)
class Ferramenta:
    nome: str
    descricao: str
    categoria: str
    executar: Callable  # (Contexto, args: dict) -> Resultado
    parametros: tuple = ()
    canais: tuple = CANAIS
    # segurança e controle
    risco: Risco = Risco.BAIXO
    altera: bool = False  # tem efeito: não roda duas ao mesmo tempo, nem se repete
    permissoes: tuple = ()
    requisitos: tuple = ()
    confirmacao: bool = False  # a própria ação pede confirmação antes do efeito
    prazo_s: float | None = None  # só na conversa ao vivo; None é o prazo padrão
    cancelamento: str = "descarta_resultado"
    bloqueia_apos_internet: bool | None = None  # None segue "altera"
    consulta_externa: bool = False  # devolve links e conta como leitura da internet, mesmo se falhar
    protegida: bool = False  # básica do Simão: não pode ser removida
    # o que a política mostra e confere
    impacto: str = ""  # o que acontece no computador
    riscos: str = ""
    alvo: Callable | None = None  # (texto) -> Path | None: a pasta em que mexe
    alvo_param: str = ""
    interna: bool = False  # só muda dado do próprio Simão: vale até no modo consultivo
    verificar: Callable | None = None  # (Contexto, args) -> True, False ou None: o efeito está lá?
    # como a conversa por texto pede esta ferramenta
    acao_texto: str = ""
    instrucao_texto: str = ""
    ordem_texto: int = 0
    termo_texto: str = ""  # parâmetro que recebe o "termo"
    pedido_texto: str = ""  # "se_vazio" ou "sempre": usar o que a pessoa escreveu
    exige_termo: bool = False
    exige_no_pedido: str = ""  # só roda se a pessoa escreveu isto
    recusa_sem_pedido: str = ""
    recado: str = ""  # dito antes de começar
    resumir: bool = False  # o resultado vai para o modelo resumir
    reserva: str = ""  # ferramenta usada se esta não trouxer itens

    @property
    def bloqueada_apos_internet(self) -> bool:
        return self.altera if self.bloqueia_apos_internet is None else self.bloqueia_apos_internet

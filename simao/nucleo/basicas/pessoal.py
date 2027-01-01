"""O que o Simão guarda sobre a pessoa."""
import logging

from ... import registro
from ...memoria import sensivel
from ..contrato import Ferramenta, Parametro, Resultado, Risco

NAO_GRAVEI = "Não consegui gravar isso na memória."
NAO_GUARDO = "Isso eu não guardo na memória: parece um dado sensível."
MEMORIA_DESLIGADA = "Minha memória está desligada, então não guardei isso."
JA_SABIA = "Isso eu já sabia, pode deixar."
log = logging.getLogger(__name__)


def _lembrar(ctx, args):
    """A resposta diz o que de fato aconteceu com a memória."""
    c, fato = ctx.servicos, args.get("fato", "")
    if not c.config.memoria_ligada:
        return Resultado(MEMORIA_DESLIGADA, ok=False, codigo="desligada")
    if sensivel(fato):
        return Resultado(NAO_GUARDO, ok=False, codigo="recusada")
    try:
        novo = c.memoria.adicionar(fato)
    except OSError as erro:
        log.warning("memória não gravada: %s", registro.resumo(erro))
        return Resultado(NAO_GRAVEI, ok=False, codigo="gravacao")
    return Resultado("ok") if novo else Resultado(JA_SABIA, codigo="ja_sabia")


def _definir_nome(ctx, args):
    c = ctx.servicos
    anterior, c.config.nome_usuario = c.config.nome_usuario, args.get("nome", "")[:40]
    try:
        c.salvar(c.config)
    except Exception:
        c.config.nome_usuario = anterior  # o que não foi salvo não vale
        raise
    return Resultado(f"Combinado! Vou te chamar de {c._nome()}.")


def _lembrado(ctx, args):
    return ctx.servicos.memoria.conhece(args.get("fato", ""))


def _nome_trocado(ctx, args):
    return ctx.servicos.config.nome_usuario == args.get("nome", "")[:40]


# no texto não é uma ação: os fatos vêm no campo "lembrar" de qualquer resposta
LEMBRAR = Ferramenta(
    "lembrar", "Guardar um fato duradouro que o usuário disse sobre si", "memoria", _lembrar,
    parametros=(Parametro("fato", "o fato"),), risco=Risco.MEDIO, altera=True, permissoes=("memoria.gravar",),
    cancelamento="antes_do_efeito", protegida=True, interna=True, verificar=_lembrado)

DEFINIR_NOME = Ferramenta(
    "definir_nome", "Mudar como o usuário quer ser chamado", "configuracao", _definir_nome,
    parametros=(Parametro("nome", "o nome"),), canais=("texto",), altera=True, permissoes=("alterar_configuracoes",),
    cancelamento="antes_do_efeito", protegida=True, interna=True, verificar=_nome_trocado,
    acao_texto="definir_nome", termo_texto="nome", exige_termo=True, ordem_texto=90,
    instrucao_texto='- "definir_nome": o usuário diz como quer ser chamado; "termo" é o nome.')

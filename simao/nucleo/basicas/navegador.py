"""Pesquisa e leitura no navegador do próprio Simão."""
from ... import cancelamento
from ..contrato import Ferramenta, Parametro, Resultado, Risco
from .consultas import LONGO


def _pagina(ctx, texto: str, **extra) -> Resultado:
    if ctx.canal == "voz":
        texto = texto or "A página está vazia."
    return Resultado(texto, de_fora=True, **extra)


def _pesquisar(ctx, args):
    texto = ctx.servicos.pagina.pesquisar_google(args.get("termo", ""))
    cancelamento.conferir()
    return _pagina(ctx, texto)


def _ler(ctx, args):
    pagina = ctx.servicos.pagina
    texto = pagina.texto_atual()
    cancelamento.conferir()
    politica = getattr(ctx.servicos, "seguranca", None)
    pode = politica is None or politica.permitido("captura_tela")
    imagem = (pagina.captura_png() or None) if ctx.canal == "texto" and pode else None
    return _pagina(ctx, texto, imagem=imagem)


_NAVEGADOR = dict(categoria="navegador", risco=Risco.MEDIO, requisitos=("internet", "navegador"),
                  resumir=True, protegida=True)

PESQUISAR = Ferramenta(
    "pesquisar_google", "Pesquisar no Google, só se o usuário pedir", executar=_pesquisar,
    parametros=(Parametro("termo", "a pesquisa", maximo=LONGO),),
    altera=True, permissoes=("internet",), prazo_s=60.0,
    acao_texto="google", termo_texto="termo", pedido_texto="se_vazio", ordem_texto=50,
    instrucao_texto='- "google": somente quando o usuário pedir para procurar ou pesquisar; "termo" é a pesquisa.',
    **_NAVEGADOR)

LER = Ferramenta(
    "ler_pagina", "Ler a página aberta no navegador do Simão", executar=_ler,
    permissoes=("navegador.ler",),
    acao_texto="ver_pagina", ordem_texto=60,
    instrucao_texto='- "ver_pagina": o usuário fala da página aberta ou do que está na tela do navegador.',
    **_NAVEGADOR)

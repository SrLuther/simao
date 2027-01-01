"""Notícias, previsão, Wikipédia e o modelo forte."""
from ... import cancelamento
from ...ia import ErroIA
from ...tempo import dia_pedido, frase
from ..contrato import Ferramenta, Parametro, Resultado, Risco

LONGO = 200_000  # recebe o que a pessoa escreveu inteiro
PENSADOR = """Você é o Simão, assistente com cara de gato preto, descontraído e bem-humorado (sério em
assuntos graves). Responda somente em português do Brasil, com cuidado e exatidão. A resposta será
lida em voz alta: texto corrido e direto, sem listas, fórmulas, markdown nem emojis. Não invente.
Escreva números e resultados em algarismos (ex.: 4395,66), sem arredondar além do pedido.
Nome do usuário: {nome}."""
AVISO_PENSANDO = "Essa merece miolo! Deixa eu pensar um pouquinho."


def _itens(itens) -> Resultado:
    cancelamento.conferir()  # atrasada não deixa links para a resposta seguinte
    texto = "\n".join(f"{i.data} {i.titulo}: {i.trecho}" for i in itens) or "Nada encontrado."
    return Resultado(texto, itens=tuple(itens), de_fora=True)


def _noticias(ctx, args):
    return _itens(ctx.servicos.fontes.noticias(args.get("assunto", "")))


def _wikipedia(ctx, args):
    return _itens(ctx.servicos.fontes.wikipedia(args.get("assunto", "")))


def _previsao(ctx, args):
    c = ctx.servicos
    previsao = c.fontes.previsao(args.get("cidade") or c.config.cidade,
                                 dia=dia_pedido(ctx.pedido, args.get("dia")))
    return Resultado(frase(previsao))


def _pensar(ctx, args):
    c = ctx.servicos
    pedido = [{"role": "system", "content": PENSADOR.format(nome=c._nome())},
              *ctx.historico, {"role": "user", "content": args.get("pergunta", "")}]
    try:
        r = c.ia.perguntar(pedido, pensar=True)
    except ErroIA:
        if ctx.canal == "voz":
            raise
        r = c.ia.perguntar(pedido)  # o rápido responde se o forte estiver fora
    return Resultado(r.texto, provedor=r.provedor)


_INTERNET = dict(categoria="internet", permissoes=("internet",), requisitos=("internet",),
                 protegida=True)

NOTICIAS = Ferramenta(
    "noticias", "Notícias de hoje", executar=_noticias,
    parametros=(Parametro("assunto", "vazio para as principais", maximo=LONGO),),
    consulta_externa=True, resumir=True, reserva="pesquisar_google",
    acao_texto="noticias", termo_texto="assunto", ordem_texto=20,
    instrucao_texto='- "noticias": notícias ou fatos recentes; "termo" é o assunto, vazio para as principais.',
    **_INTERNET)

PREVISAO = Ferramenta(
    "previsao_do_tempo", "Previsão do tempo", executar=_previsao,
    parametros=(Parametro("cidade", "vazio para a cidade atual"), Parametro("dia", "0 hoje, 1 amanhã, até 6")),
    acao_texto="tempo", termo_texto="cidade", ordem_texto=40,
    instrucao_texto="""\
- "tempo": qualquer pergunta sobre tempo, chuva ou temperatura, de hoje até daqui a 6 dias. "termo" é
  a cidade só se o usuário disser uma; senão deixe vazio e nunca pergunte a cidade, porque o aplicativo
  já a descobre. Acrescente "dia": 0 para hoje, 1 para amanhã, e assim por diante.""",
    **_INTERNET)

WIKIPEDIA = Ferramenta(
    "wikipedia", "Consultar um fato", executar=_wikipedia,
    parametros=(Parametro("assunto", "o que consultar", maximo=LONGO),),
    consulta_externa=True, resumir=True, reserva="pesquisar_google",
    acao_texto="wikipedia", termo_texto="assunto", pedido_texto="se_vazio", ordem_texto=30,
    instrucao_texto='- "wikipedia": fato geral que você precisa conferir; "termo" é o assunto.',
    **_INTERNET)

PENSAR = Ferramenta(
    "pensar", "Passar pergunta difícil a um modelo mais forte", "raciocinio", _pensar,
    parametros=(Parametro("pergunta", "a pergunta completa", maximo=LONGO),),
    risco=Risco.BAIXO, permissoes=("ia.consultar",), requisitos=("internet", "chave_ia"), prazo_s=130.0,
    protegida=True, recado=AVISO_PENSANDO,
    acao_texto="pensar", termo_texto="pergunta", pedido_texto="sempre", ordem_texto=10,
    instrucao_texto="""\
- "pensar": perguntas difíceis (cálculos, análises, comparações, planos, explicações longas,
  programação ou redação); deixe "resposta" vazia.""")

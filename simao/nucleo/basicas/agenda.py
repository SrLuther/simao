"""Compromissos. A lógica continua em simao/agenda.py."""
from ...agenda import _ler_dia, _ler_horario, _palavras, _simples
from ..contrato import Ferramenta, Parametro, Resultado, Risco


def _agenda(acao: str):
    def executar(ctx, args):
        texto, de_fora = ctx.servicos.agenda.executar(acao, args)
        return Resultado(texto, de_fora=de_fora)

    return executar


def _marcado(ctx, args):
    horario = _ler_horario(str(args.get("quando") or ""))
    texto = _simples(" ".join(str(args.get("termo") or "").split()).rstrip(".")[:200])
    return any(c.quando == horario and _simples(c.texto) == texto for c in ctx.servicos.agenda.listar())


def _desmarcado(ctx, args):
    palavras = _palavras(str(args.get("termo") or ""))
    quando = str(args.get("quando") or "")
    horario, dia = _ler_horario(quando), _ler_dia(quando)
    if not (palavras or horario or dia):
        return None
    return not any((not palavras or palavras <= _palavras(c.texto)) and (not horario or c.quando == horario)
                   and (horario or not dia or c.quando.date() <= dia <= c.ultimo_dia)
                   for c in ctx.servicos.agenda.listar())


_AGENDA = dict(categoria="agenda", requisitos=("agenda",), protegida=True)

MARCAR = Ferramenta(
    "marcar_compromisso", "Marcar um compromisso ou lembrete (sem repetição)",
    executar=_agenda("marcar_compromisso"),
    parametros=(Parametro("termo", "o que lembrar"),
                Parametro("quando", "AAAA-MM-DDTHH:MM local; vazio se o horário não foi dito")),
    risco=Risco.MEDIO, altera=True, permissoes=("agenda.escrever",), cancelamento="antes_do_efeito",
    verificar=_marcado, acao_texto="marcar_compromisso", termo_texto="termo", ordem_texto=100,
    instrucao_texto="""\
- "marcar_compromisso": pede para lembrar ou agendar algo em um dia; "termo" é o que lembrar e "quando"
  é a data e hora local no formato AAAA-MM-DDTHH:MM. Se o horário não foi dito com clareza, deixe
  "quando" vazio: nunca invente. Não há repetição diária nem semanal.""",
    **_AGENDA)

LISTAR = Ferramenta(
    "listar_compromissos", "Ver os compromissos marcados", executar=_agenda("listar_compromissos"),
    parametros=(Parametro("periodo", "hoje, amanha, semana, AAAA-MM-DD ou vazio para todos"),),
    permissoes=("agenda.ler",), acao_texto="listar_compromissos", ordem_texto=110,
    instrucao_texto="""\
- "listar_compromissos": pergunta o que tem marcado; "periodo" é "hoje", "amanha", "semana", uma data
  AAAA-MM-DD ou vazio para todos.""",
    **_AGENDA)

DESMARCAR = Ferramenta(
    "desmarcar_compromisso", "Desmarcar um compromisso", executar=_agenda("desmarcar_compromisso"),
    parametros=(Parametro("termo", "o que desmarcar"),
                Parametro("quando", "AAAA-MM-DD ou AAAA-MM-DDTHH:MM, se o usuário disse"),
                Parametro("confirmado", "true só depois de o usuário responder que quer mesmo apagar")),
    risco=Risco.MEDIO, altera=True, permissoes=("agenda.escrever",), cancelamento="antes_do_efeito",
    verificar=_desmarcado,
    confirmacao=True,  # só para os que vieram do Google (simao/agenda.py)
    acao_texto="desmarcar_compromisso", termo_texto="termo", ordem_texto=120,
    instrucao_texto="""\
- "desmarcar_compromisso": "termo" é o que desmarcar e "quando" a data (AAAA-MM-DD ou AAAA-MM-DDTHH:MM),
  só com o que o usuário disse. Acrescente "confirmado": true apenas quando ele responder que sim à
  sua pergunta se quer mesmo apagar.""",
    **_AGENDA)

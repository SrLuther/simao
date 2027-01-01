"""As ferramentas que o Simão já tinha. A ordem é a das declarações enviadas à voz."""
from . import agenda, computador, consultas, navegador, pessoal

BASICAS = (
    consultas.NOTICIAS, consultas.PREVISAO, consultas.WIKIPEDIA, consultas.PENSAR,
    navegador.PESQUISAR, navegador.LER,
    computador.ABRIR_PASTA, computador.LIGAR, computador.DESLIGAR, computador.ESTADO,
    pessoal.LEMBRAR,
    agenda.MARCAR, agenda.LISTAR, agenda.DESMARCAR,
    pessoal.DEFINIR_NOME,  # só no texto
)

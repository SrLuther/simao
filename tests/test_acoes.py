"""Ações que passam do tempo: cancelar o que dá, controlar o resto, nunca repetir nem trocar respostas."""
import asyncio
import threading
import time
from types import SimpleNamespace as NS

import pytest

from simao import cancelamento
from simao.agenda import Agenda
from simao.configuracao import Config
from simao.ia import ClienteIA
from simao.remoto import Estado, Remoto
from simao.voz import acoes, vivo


@pytest.fixture(autouse=True)
def carencia(monkeypatch):
    monkeypatch.setattr(acoes, "CARENCIA_S", 0.2)


def rodar(gerente, nome, funcao, args=None, prazo=0.1):
    return asyncio.run(gerente.executar(nome, args or {}, funcao, prazo))


def esperar(condicao, limite=3.0):
    fim = time.monotonic() + limite
    while not condicao() and time.monotonic() < fim:
        time.sleep(0.01)
    assert condicao()


class Presa:
    """Ação que só termina quando o teste mandar."""

    def __init__(self, resultado="feito", cancelavel=False):
        self.solta, self.chamadas, self.resultado, self.cancelavel = threading.Event(), 0, resultado, cancelavel

    def __call__(self):
        self.chamadas += 1
        while not self.solta.wait(0.01):
            if self.cancelavel:
                cancelamento.conferir()
        return self.resultado


def test_acao_rapida_devolve_o_resultado_e_pode_repetir():
    g = acoes.Acoes()
    for _ in range(2):
        ex = rodar(g, "abrir_pasta", lambda: "Abri.")
        assert ex.texto == "Abri."
        g.entregue(ex)


def test_cancelavel_diz_que_cancelou_so_depois_de_parar():
    g, presa = acoes.Acoes(), Presa(cancelavel=True)
    ex = rodar(g, "noticias", presa)
    assert "cancelei" in ex.texto and g.em_execucao() == []


def test_nao_cancelavel_diz_que_ainda_esta_executando():
    g, presa = acoes.Acoes(), Presa()
    ex = rodar(g, "marcar_compromisso", presa)
    assert "não foi cancelada" in ex.texto and "cancelei" not in ex.texto
    assert g.em_execucao() == ["marcar_compromisso"]
    presa.solta.set()


@pytest.mark.parametrize("args", [{"termo": "ana"}, {"termo": "outra coisa"}])
def test_quem_age_nao_comeca_de_novo_enquanto_o_anterior_roda(args):
    g, presa = acoes.Acoes(), Presa()
    rodar(g, "marcar_compromisso", presa, {"termo": "ana"})
    ex = rodar(g, "marcar_compromisso", presa, args)
    assert presa.chamadas == 1 and "não" in ex.texto and "execução" in ex.texto
    presa.solta.set()


def test_consulta_diferente_pode_correr_junto_mas_a_igual_nao():
    g, presa = acoes.Acoes(), Presa()
    rodar(g, "wikipedia", presa, {"assunto": "Gato"})
    assert "execução" in rodar(g, "wikipedia", presa, {"assunto": "gato "}).texto and presa.chamadas == 1
    assert rodar(g, "wikipedia", lambda: "cães", {"assunto": "cão"}).texto == "cães"
    presa.solta.set()


def test_o_que_terminou_atrasado_nao_e_feito_outra_vez():
    avisos = []
    g, presa = acoes.Acoes(ao_terminar_atrasada=lambda n, t: avisos.append((n, t))), Presa("Marcado.")
    rodar(g, "marcar_compromisso", presa, {"termo": "ana"})
    presa.solta.set()
    esperar(lambda: avisos)
    ex = rodar(g, "marcar_compromisso", presa, {"termo": "ana"})
    assert presa.chamadas == 1 and "já tinha terminado" in ex.texto and "Marcado." in ex.texto
    assert avisos == [("marcar_compromisso", "Marcado.")]
    # só uma vez: se a pessoa insistir, é um pedido novo
    assert rodar(g, "marcar_compromisso", lambda: "Já estava marcado.", {"termo": "ana"}).texto == "Já estava marcado."


def test_resultado_atrasado_nao_responde_a_outro_pedido():
    g, presa = acoes.Acoes(), Presa("resultado do primeiro")
    rodar(g, "marcar_compromisso", presa, {"termo": "ana"})
    presa.solta.set()
    esperar(lambda: not g.em_execucao())
    ex = rodar(g, "marcar_compromisso", lambda: "resultado do segundo", {"termo": "bia"})
    assert ex.texto == "resultado do segundo"


def test_consulta_atrasada_e_descartada():
    g, presa = acoes.Acoes(), Presa("notícia velha")
    rodar(g, "noticias", presa)
    presa.solta.set()
    esperar(lambda: not g.em_execucao())
    assert rodar(g, "noticias", lambda: "notícia nova").texto == "notícia nova"


def test_resposta_que_nao_chegou_ao_modelo_nao_vira_acao_dobrada():
    g, feitas = acoes.Acoes(), []
    rodar(g, "abrir_pasta", lambda: feitas.append(1) or "Abri.")  # sem g.entregue: a conexão caiu
    ex = rodar(g, "abrir_pasta", lambda: feitas.append(1) or "Abri.")
    assert feitas == [1] and "Abri." in ex.texto


def test_conversa_encerrada_no_meio_mantem_o_controle():
    g, presa = acoes.Acoes(), Presa()

    async def cancelar():
        t = asyncio.create_task(g.executar("abrir_pasta", {}, presa, 10))
        await asyncio.sleep(0.05)
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)

    asyncio.run(cancelar())
    assert g.em_execucao() == ["abrir_pasta"]
    assert "execução" in rodar(g, "abrir_pasta", presa).texto and presa.chamadas == 1
    presa.solta.set()


def cancelada_agora():
    cancelamento._atual.evento = threading.Event()
    cancelamento._atual.evento.set()


@pytest.fixture
def limpo():
    yield
    cancelamento._atual.evento = None


def test_cancelado_nao_marca_nem_apaga(tmp_path, limpo):
    agenda = Agenda(tmp_path)
    agenda.marcar("dentista", "2099-01-01T10:00")
    cancelada_agora()
    with pytest.raises(cancelamento.Cancelada):
        agenda.marcar("outro", "2099-01-02T10:00")
    with pytest.raises(cancelamento.Cancelada):
        agenda.desmarcar("dentista")
    assert [c.texto for c in agenda.listar()] == ["dentista"]


def test_cancelado_nao_tenta_o_segundo_provedor(limpo):
    chamadas = []

    def postar(url, **kw):
        chamadas.append(url)
        cancelada_agora()
        return NS(status_code=500, text="")

    ia = ClienteIA(Config(chave_nvidia="a", chave_gemini="b"), postar)
    with pytest.raises(cancelamento.Cancelada):
        ia.perguntar([{"role": "user", "content": "x"}])
    assert len(chamadas) == 1


def test_cancelado_depois_da_confirmacao_nao_liga_o_acesso_remoto(limpo):
    remoto = Remoto(porta=lambda: False, localizar=lambda: "tr.exe", confirmar=lambda: cancelada_agora() or True)
    rodados = []
    remoto._conferir = lambda: None
    remoto._rodar = lambda *a, **k: rodados.append(a) or ""
    remoto._ler = lambda saida: Estado(True, "https://x")
    with pytest.raises(cancelamento.Cancelada):
        remoto.ligar()
    assert rodados == []


def test_consulta_cancelada_nao_deixa_links_para_a_proxima_resposta(limpo):
    fontes = NS(noticias=lambda a: cancelada_agora() or ["item"])
    f = vivo.Ferramentas(NS(fontes=fontes, agenda=None))
    with pytest.raises(cancelamento.Cancelada):
        f.executar("noticias", {})
    assert f.links == []


def test_acesso_remoto_tem_prazo_maior_que_a_espera_pela_confirmacao():
    from simao.ui.remoto import AcessoRemoto

    assert vivo.PRAZOS_S["ligar_acesso_remoto"] * 1000 > AcessoRemoto.limite_ms + 90_000
    assert vivo.PRAZOS_S["desligar_acesso_remoto"] > 90


def test_espera_pela_pagina_para_quando_cancelada(app, limpo):
    from simao.ui.navegador import PonteNavegador

    ponte = PonteNavegador(NS(visao=NS(stop=lambda: None)))
    cancelada_agora()
    inicio = time.monotonic()
    with pytest.raises(cancelamento.Cancelada):
        ponte._na_principal(lambda entregar: None, limite=10)
    assert time.monotonic() - inicio < 2

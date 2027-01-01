"""Regressões da etapa 2A.1: confirmação da memória (D01) e raciocínio sem resposta (D02)."""
import json
import threading
import time
from datetime import datetime

import pytest
import requests

from simao import agenda as modulo_agenda
from simao import cancelamento, conversa
from simao import memoria as modulo_memoria
from simao.agenda import Agenda as AgendaReal
from simao.configuracao import Config
from simao.conversa import Fala
from simao.ia import PROVEDORES, ClienteIA, ErroIA
from simao.memoria import Memoria
from simao.nucleo.basicas.consultas import PENSAR
from simao.ui import janela as modulo_janela
from simao.ui.janela import JanelaPrincipal
from simao.voz.vivo import Ferramentas
from tests.test_conversa import IA, Fontes, nova
from tests.test_janela import esperar

PEDIDO = "Lembre que eu gosto de café."
CONTA = "calcule 989/222*987-23*6%"


class IAPapeis(IA):
    def perguntar(self, mensagens, imagem_png=None, pensar=False):
        return super().perguntar(mensagens, imagem_png)


def textos(memoria):
    return [f.texto for f in memoria.listar()]


def sem_disco(*_):
    raise OSError(28, "disco cheio")


# ---------------------------------------------------------------- D01: memória

@pytest.mark.parametrize("dados", [
    # o que a Nvidia devolveu de verdade
    {"acao": "lembrar", "termo": "", "resposta": "", "lembrar": ["gosto de café"]},
    {"acao": "responder", "resposta": "", "lembrar": ["gosto de café"]},
    {"acao": "responder", "resposta": None, "lembrar": ["gosto de café"]},
    {"lembrar": ["gosto de café"]},
])
def test_gravou_com_resposta_incompleta_confirma(tmp_path, dados):
    c, _, memoria, _ = nova(tmp_path, IA(dados))
    assert c.responder(PEDIDO).texto == conversa.ANOTADO
    assert textos(memoria) == ["gosto de café"]


def test_json_cortado_nao_grava_nem_finge_que_gravou(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA('{"acao": "responder", "lembrar": ["gosto de café"], "resposta": "Ano'))
    assert c.responder(PEDIDO).texto == f"{conversa.TROPECO} {conversa.NADA_NOVO}"
    assert textos(memoria) == []


def test_falha_na_resposta_depois_de_gravar_nao_nega_a_gravacao(tmp_path):
    ia = IA({"acao": "google", "termo": "café", "lembrar": ["gosto de café"]}, ErroIA("A IA caiu."))
    c, _, memoria, _ = nova(tmp_path, ia)
    fala = c.responder("gosto de café, pesquise sobre café").texto
    assert fala.startswith(conversa.GUARDEI) and "A IA caiu." in fala
    assert textos(memoria) == ["gosto de café"]


def test_falha_real_de_gravacao_e_dita_e_pode_ser_repetida(tmp_path, monkeypatch):
    dados = {"acao": "responder", "resposta": "Ok, anotado!", "lembrar": ["gosto de café"]}
    c, _, memoria, _ = nova(tmp_path, IA(dados, dados))
    with monkeypatch.context() as m:
        m.setattr(modulo_memoria, "gravar_json", sem_disco)
        fala = c.responder(PEDIDO).texto
    assert fala == conversa.NAO_GRAVEI and textos(memoria) == []
    assert c.responder(PEDIDO).texto == "Ok, anotado!"
    assert textos(Memoria(tmp_path)) == ["gosto de café"]


def test_falha_de_gravacao_nao_derruba_o_resto_do_pedido(tmp_path, monkeypatch):
    c, _, _, _ = nova(tmp_path, IA({"acao": "abrir_pasta", "termo": "downloads", "lembrar": ["usa downloads"]}))
    c.abrir_pasta = lambda nome: "Abri."
    monkeypatch.setattr(modulo_memoria, "gravar_json", sem_disco)
    assert c.responder("abra downloads").texto == f"Abri. {conversa.NAO_GRAVEI}"


def test_repetir_nao_duplica_e_avisa_que_ja_sabe(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA({"acao": "lembrar", "lembrar": ["gosto de café"]},
                                         {"acao": "lembrar", "lembrar": ["Gosto de café."]}))
    c.responder(PEDIDO)
    assert c.responder(PEDIDO).texto == conversa.JA_SABIA
    assert textos(memoria) == ["gosto de café"]


def test_dado_sensivel_nao_e_confirmado(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA({"acao": "responder", "resposta": "Anotado!",
                                          "lembrar": ["a senha é abc"]}))
    assert c.responder("Lembre que a senha é abc").texto == conversa.NAO_GUARDO
    assert textos(memoria) == []


def test_memoria_desligada_nao_finge_que_anotou(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA({"acao": "responder", "resposta": "Anotado!",
                                          "lembrar": ["gosto de café"]}), memoria_ligada=False)
    assert c.responder(PEDIDO).texto == conversa.MEMORIA_DESLIGADA
    assert textos(memoria) == []


class Agenda:
    def __init__(self):
        self.pedidos = []

    def nova_fala(self):
        pass

    def executar(self, acao, dados):
        self.pedidos.append(acao)
        return "agenda ok", False


@pytest.mark.parametrize("quando", ["", "sempre", None])
def test_lembre_que_sem_data_vai_para_a_memoria_e_nao_para_a_agenda(tmp_path, quando):
    c, _, memoria, _ = nova(tmp_path, IA({"acao": "marcar_compromisso", "termo": "gosto de café", "quando": quando,
                                          "resposta": "", "lembrar": ["gosto de café"]}))
    c.agenda = Agenda()
    assert c.responder(PEDIDO).texto == conversa.ANOTADO
    assert c.agenda.pedidos == [] and textos(memoria) == ["gosto de café"]


@pytest.mark.parametrize("pedido,quando", [
    ("Lembre que eu tenho médico", "2027-01-02T10:00"),  # com data é compromisso
    ("me lembre de ligar para a Bia", ""),  # "me lembre de" é lembrete: a agenda pergunta quando
])
def test_compromisso_continua_indo_para_a_agenda(tmp_path, pedido, quando):
    c, _, memoria, _ = nova(tmp_path, IA({"acao": "marcar_compromisso", "termo": "x", "quando": quando,
                                          "lembrar": ["x"]}))
    c.agenda = Agenda()
    assert c.responder(pedido).texto == "agenda ok" and textos(memoria) == []


def test_nome_que_nao_foi_salvo_volta_ao_anterior(tmp_path):
    c, config, _, _ = nova(tmp_path, IA({"acao": "definir_nome", "termo": "Bia"}))
    c.salvar = sem_disco
    assert "Bia" not in c.responder("me chame de Bia").texto
    assert config.nome_usuario == "Ana"


@pytest.mark.parametrize("cfg,fato,esperado", [
    ({}, "gosto de café", "ok"),
    ({}, "a senha é abc", conversa.NAO_GUARDO),
    ({"memoria_ligada": False}, "gosto de café", conversa.MEMORIA_DESLIGADA),
])
def test_voz_recebe_o_resultado_real_da_memoria(tmp_path, cfg, fato, esperado):
    c, *_ = nova(tmp_path, IA(), **cfg)
    assert Ferramentas(c).executar("lembrar", {"fato": fato}) == esperado


# ---------------------------------------------------------------- D02: raciocínio

class R:
    def __init__(self, texto="", status=200):
        self.status_code, self.text, self._texto = status, "", texto

    def json(self):
        return {"choices": [{"message": {"content": self._texto}}]}


def postar(por_modelo):
    """Cada modelo devolve um R ou levanta uma exceção; o resto responde {"acao": "pensar"}."""
    def _postar(url, json=None, **_):
        saida = por_modelo.get(json["model"], R('{"acao": "pensar"}'))
        if isinstance(saida, BaseException):
            raise saida
        return saida
    return _postar


def com_provedores(tmp_path, por_modelo, preferido="nvidia"):
    c, config, _, _ = nova(tmp_path, None, chave_nvidia="n", chave_gemini="g", provedor_preferido=preferido)
    c.ia = ClienteIA(config, postar(por_modelo))
    return c


FORTES = [PROVEDORES[p]["pensador"] for p in ("nvidia", "gemini")]


@pytest.mark.parametrize("preferido", ["nvidia", "gemini"])
@pytest.mark.parametrize("falha", [R(""), R("<think>só pensei</think>"), R(status=404), R(status=503),
                                   requests.Timeout(), requests.ConnectionError()])
def test_forte_falhando_de_qualquer_jeito_ainda_responde(tmp_path, preferido, falha):
    rapido = PROVEDORES[preferido]["texto"]
    do_rapido = iter([R('{"acao": "pensar"}'), R("Dá 4395,66.")])
    fortes = postar({m: falha for m in FORTES})

    def _postar(url, json=None, **_):
        return next(do_rapido) if json["model"] == rapido else fortes(url, json=json)

    c = com_provedores(tmp_path, {}, preferido)
    c.ia._postar = _postar
    assert c.responder(CONTA).texto == "Dá 4395,66."


@pytest.mark.parametrize("falha,motivo", [(R(""), "resposta vazia"), (requests.Timeout(), "demorou demais"),
                                          (R(status=429), "limite de uso")])
def test_forte_e_reserva_falhando_termina_com_o_motivo(tmp_path, falha, motivo):
    pedidos = iter([R('{"acao": "pensar"}')])

    def _postar(url, json=None, **_):
        r = next(pedidos, falha)
        if isinstance(r, BaseException):
            raise r
        return r

    c = com_provedores(tmp_path, {})
    c.ia._postar = _postar
    assert motivo in c.responder(CONTA).texto


def test_excecao_no_raciocinio_vira_resposta(tmp_path):
    c, *_ = nova(tmp_path, IAPapeis({"acao": "pensar"}, RuntimeError("boom")))
    assert "Algo deu errado" in c.responder(CONTA).texto


def test_log_diz_qual_papel_falhou(tmp_path, caplog):
    forte = PROVEDORES["nvidia"]["pensador"]
    c = com_provedores(tmp_path, {forte: R(status=404)})
    c.ia.perguntar([{"role": "user", "content": "x"}], pensar=True)
    assert "pensador" in caplog.text


def test_o_forte_da_nvidia_nao_e_o_modelo_indisponivel():
    assert "nemotron-3-ultra" not in PROVEDORES["nvidia"]["pensador"]


def test_cancelado_durante_o_modelo_nao_faz_nada_nem_entra_no_historico(tmp_path):
    evento = threading.Event()

    class Demorada(IA):
        def perguntar(self, *a, **k):
            evento.set()
            return super().perguntar(*a, **k)

    c, _, memoria, _ = nova(tmp_path, Demorada({"acao": "responder", "resposta": "tarde", "lembrar": ["x y"]}))
    cancelamento.usar(evento)
    try:
        with pytest.raises(cancelamento.Cancelada):
            c.responder("oi, tudo bem?")
    finally:
        cancelamento.usar(threading.Event())
    assert c.historico == [] and textos(memoria) == []


def test_cancelado_depois_do_efeito_entrega_o_que_foi_feito(tmp_path):
    evento = threading.Event()
    c, *_ = nova(tmp_path, IA({"acao": "abrir_pasta", "termo": "downloads"}), Fontes())
    c.abrir_pasta = lambda nome: (evento.set(), "Abri.")[1]
    cancelamento.usar(evento)
    try:
        assert c.responder("abra downloads").texto == "Abri."
    finally:
        cancelamento.usar(threading.Event())


# ---------------------------------------------------------------- D02: entrega à tela

class Presa:
    """Responde quando o teste soltar; `saida` é o que responder ou levantar."""

    def __init__(self, saida):
        self.saida, self.soltar, self.pedidos = saida, threading.Event(), []

    def responder(self, texto):
        self.pedidos.append(texto)
        assert self.soltar.wait(5)
        if isinstance(self.saida, BaseException):
            raise self.saida
        return Fala(self.saida)


def montar_janela(tmp_path, conversa_falsa):
    return JanelaPrincipal(conversa_falsa, Config(), Memoria(tmp_path))


def livre(janela):
    return not janela.ocupado and janela.botao_enviar.isEnabled()


@pytest.mark.parametrize("erro", [RuntimeError("x"), KeyError("y"), SystemExit(1)])
def test_excecao_fora_da_conversa_nao_abandona_o_pedido(app, tmp_path, erro):
    falsa = Presa(erro)
    falsa.soltar.set()
    janela = montar_janela(tmp_path, falsa)
    janela.enviar(CONTA)
    esperar(app, lambda: livre(janela))
    assert modulo_janela.FALHA in janela.historico.toPlainText()


def test_voz_que_quebra_nao_prende_a_janela(app, tmp_path):
    class Voz:
        def falar(self, texto):
            raise RuntimeError("som")

    janela = montar_janela(tmp_path, None)
    janela.voz = Voz()
    janela.ocupado = True
    janela._mostrar_fala(Fala("Dá 4395,66."))
    assert livre(janela) and "4395,66" in janela.historico.toPlainText()


def test_limite_de_tempo_encerra_e_a_resposta_atrasada_aparece(app, tmp_path):
    falsa = Presa("Dá 4395,66.")
    janela = montar_janela(tmp_path, falsa)
    janela.limite_ms = 30
    janela.enviar(CONTA)
    esperar(app, lambda: livre(janela))
    assert modulo_janela.LIMITE in janela.historico.toPlainText()
    falsa.soltar.set()
    esperar(app, lambda: "4395,66" in janela.historico.toPlainText())
    assert modulo_janela.ATRASADA in janela.historico.toPlainText()


def test_atrasada_nao_libera_o_pedido_seguinte(app, tmp_path):
    falsa = Presa(cancelamento.Cancelada())
    janela = montar_janela(tmp_path, falsa)
    janela.limite_ms = 30
    janela.enviar("primeiro")
    esperar(app, lambda: livre(janela))
    janela.limite_ms = 60_000
    segunda = Presa("segunda resposta")
    janela.conversa = segunda
    janela.enviar("segundo")
    falsa.soltar.set()
    esperar(app, lambda: modulo_janela.CANCELADO in janela.historico.toPlainText())
    assert janela.ocupado
    segunda.soltar.set()
    esperar(app, lambda: livre(janela))


def test_limite_de_tempo_pede_o_cancelamento(app, tmp_path):
    visto = []

    class Confere:
        def responder(self, texto):
            fim = time.monotonic() + 5
            while not cancelamento.cancelada() and time.monotonic() < fim:
                time.sleep(0.01)
            visto.append(cancelamento.cancelada())
            cancelamento.conferir()
            return Fala("não devia")

    janela = montar_janela(tmp_path, Confere())
    janela.limite_ms = 30
    janela.enviar("x")
    esperar(app, lambda: modulo_janela.CANCELADO in janela.historico.toPlainText())
    assert visto == [True] and "não devia" not in janela.historico.toPlainText()


def test_demora_avisa_que_continua_trabalhando(app, tmp_path):
    falsa = Presa("pronto!")
    janela = montar_janela(tmp_path, falsa)
    janela.demora_ms = 20
    janela.enviar("x")
    esperar(app, lambda: modulo_janela.AINDA_PENSANDO in janela.historico.toPlainText())
    falsa.soltar.set()
    esperar(app, lambda: livre(janela))


def test_pedido_abandonado_nao_manda_mais_recados(tmp_path):
    evento, avisos = threading.Event(), []

    class Demorada(IA):
        def perguntar(self, *a, **k):
            evento.set()
            return super().perguntar(*a, **k)

    c, *_ = nova(tmp_path, Demorada({"acao": "pensar"}))
    c.avisar = avisos.append
    cancelamento.usar(evento)
    try:
        with pytest.raises(cancelamento.Cancelada):
            c.responder(CONTA)
    finally:
        cancelamento.usar(threading.Event())
    assert avisos == []


def test_o_gabarito_da_conta():
    assert json.dumps(round(989 / 222 * 987 - 23 * 0.06, 2)) == "4395.66"


def test_um_forte_mudo_ainda_deixa_o_outro_responder_dentro_do_prazo_da_voz():
    """Medido em 27/12/2026: o primeiro esgotou 120 s, o segundo levou 20 s e a voz já tinha desistido."""
    esperas = []

    def _postar(url, timeout=None, **_):
        esperas.append(timeout)
        raise requests.Timeout

    with pytest.raises(ErroIA):
        ClienteIA(Config(chave_nvidia="n", chave_gemini="g"), _postar).perguntar(
            [{"role": "user", "content": "x"}], pensar=True)
    assert esperas[0] + 30 <= PENSAR.prazo_s


@pytest.mark.parametrize("operacao", ["marcar", "apagar"])
def test_agenda_que_nao_gravou_nao_finge_que_mudou(tmp_path, monkeypatch, operacao):
    agenda = AgendaReal(tmp_path, agora=lambda: datetime(2026, 12, 27, 10, 0))
    if operacao == "apagar":
        agenda.marcar("médico", "2027-01-02T10:00")
    antes = [c.texto for c in agenda.listar()]
    with monkeypatch.context() as m:
        m.setattr(modulo_agenda, "gravar_json", sem_disco)
        with pytest.raises(OSError):
            if operacao == "marcar":
                agenda.marcar("médico", "2027-01-02T10:00")
            else:
                agenda.apagar(agenda.listar()[0].id)
    assert [c.texto for c in agenda.listar()] == antes


# 2A.2: "Anotado!" seguido de "não gravei" se contradizia; agora só o programa responde
@pytest.mark.parametrize("dita,esperado", [("Anotado!", conversa.NADA_NOVO), ("", conversa.NADA_NOVO)])
def test_lembre_que_sem_fato_nao_passa_por_gravado(tmp_path, dita, esperado):
    c, _, memoria, _ = nova(tmp_path, IA({"acao": "responder", "resposta": dita, "lembrar": []}))
    assert c.responder(PEDIDO).texto == esperado and textos(memoria) == []

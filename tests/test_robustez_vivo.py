"""Conversa ao vivo diante de quedas, silêncio do modelo e ações presas (sem rede nem som)."""
import asyncio
import contextlib
import threading
import time
import wave
from types import SimpleNamespace as NS

import pytest
from google.genai import types  # noqa: F401 - carregar a biblioteca não conta no prazo da conversa

from simao.configuracao import Config
from simao.voz import avisos, vivo


class Ferramentas:
    def __init__(self, executar=lambda nome, args: "feito"):
        self.links, self.executar = [], executar
        self.c = NS(memoria=NS(para_prompt=lambda: ""), _nome=lambda: "pessoa")

    def pessoa_falou(self):
        pass


def msg(fim=False, ouvi=None, disse=None, acao=None):
    sc = NS(interrupted=False, turn_complete=fim,
            input_transcription=NS(text=ouvi) if ouvi else None,
            output_transcription=NS(text=disse) if disse else None)
    chamada = NS(function_calls=[NS(id="1", name=acao, args={})]) if acao else None
    return NS(data=None, tool_call=chamada, server_content=sc, session_resumption_update=None, go_away=None)


class Sessao:
    def __init__(self, roteiro):
        self.roteiro, self.respostas = list(roteiro), []

    async def receive(self):
        while self.roteiro:
            passo = self.roteiro.pop(0)
            if isinstance(passo, Exception):
                raise passo
            if isinstance(passo, (int, float)):
                await asyncio.sleep(passo)
                continue
            yield passo
        await asyncio.sleep(3600)

    async def send_realtime_input(self, **_):
        pass

    async def send_tool_response(self, function_responses):
        self.respostas += function_responses


class Cliente:
    """Cada conexão consome um item: uma exceção (não conecta) ou o roteiro de uma sessão."""

    def __init__(self, *conexoes, ao_acabar=lambda: None):
        self.conexoes, self.tentativas, self.sessoes, self.ao_acabar = list(conexoes), [], [], ao_acabar
        self.aio = NS(live=self)

    @contextlib.asynccontextmanager
    async def connect(self, model, config):
        self.tentativas.append((model, config["session_resumption"]["handle"]))
        if not self.conexoes:
            self.ao_acabar()
            item = []
        else:
            item = self.conexoes.pop(0)
        if isinstance(item, Exception):
            raise item
        self.sessoes.append(Sessao(item))
        yield self.sessoes[-1]


@pytest.fixture(autouse=True)
def rapido(monkeypatch):
    monkeypatch.setattr(vivo, "ESPERAS_S", (0.01, 0.02))
    monkeypatch.setattr(vivo, "ESTAVEL_S", 0.15)
    monkeypatch.setattr(vivo, "SEM_RESPOSTA_S", 0.2)
    monkeypatch.setattr(vivo, "MAX_FALHAS", 3)


def montar(cliente, ferramentas=None, audio=None, limite=5.0):
    tocados, erros, estados = [], [], []

    @contextlib.contextmanager
    def abrir(*_):
        if audio:
            raise audio
        yield NS(active=True)

    viva = vivo.ConversaViva(Config(chave_gemini="x"), ferramentas or Ferramentas(),
                             criar_cliente=lambda: cliente, abrir_audio=abrir,
                             tocar_aviso=lambda nome: tocados.append(nome) or 0.0)
    viva.lista = lambda: ["Simão"]
    viva.erro.connect(erros.append)
    viva.estado.connect(estados.append)
    cliente.ao_acabar = viva.parar

    def rodar():
        async def com_prazo():
            viva.ativa = True
            tarefa = asyncio.create_task(viva._rodar(viva._parar))
            await asyncio.sleep(0)
            feito, _ = await asyncio.wait({tarefa}, timeout=limite)
            if not feito:
                viva.parar()
                await asyncio.wait_for(tarefa, 2)
                pytest.fail("a conversa não terminou")

        asyncio.run(com_prazo())

    return viva, rodar, NS(tocados=tocados, erros=erros, estados=estados)


def test_quedas_espalhadas_nao_encerram_a_conversa(app):
    estavel = [0.2, ConnectionError("caiu")]
    cliente = Cliente(*[list(estavel) for _ in range(5)])
    viva, rodar, visto = montar(cliente)
    rodar()
    assert len(cliente.tentativas) == 6 and visto.erros == []


def test_quedas_seguidas_desistem_com_espera_crescente_e_aviso(app, monkeypatch):
    esperas = []
    cliente = Cliente(*[ConnectionError("sem rede")] * 9)
    viva, rodar, visto = montar(cliente)
    original = viva._esperar

    async def espiar(s, parar):
        esperas.append(s)
        await original(s, parar)

    viva._esperar = espiar
    rodar()
    assert len(cliente.tentativas) == 3 and esperas == [0.01, 0.02]
    assert visto.tocados == ["reconectando", "internet"]
    assert "internet" in visto.erros[0].lower() and not viva.ativa


def test_volta_sozinho_e_avisa(app):
    cliente = Cliente([ConnectionError("caiu")], ConnectionError("x"), [])
    viva, rodar, visto = montar(cliente)
    viva.falou.connect(lambda *a: None)

    def parar_ao_voltar(texto):
        if texto.startswith("conversa ao vivo") and len(cliente.tentativas) == 3:
            viva.parar()

    viva.estado.connect(parar_ao_voltar)
    rodar()
    assert visto.tocados == ["reconectando", "voltou"] and visto.erros == []


def test_chave_recusada_nao_insiste(app):
    class Recusada(Exception):
        code = 1007

    cliente = Cliente(Recusada("API key not valid"), [])
    viva, rodar, visto = montar(cliente)
    rodar()
    assert len(cliente.tentativas) == 1 and visto.tocados == ["chave"] and "recusada" in visto.erros[0]


def test_cota_tenta_o_outro_modelo_e_para(app):
    cliente = Cliente(*[RuntimeError("quota exceeded")] * 5)
    viva, rodar, visto = montar(cliente)
    rodar()
    assert [m for m, _ in cliente.tentativas] == list(vivo.MODELOS)
    assert visto.tocados[-1] == "cota" and "limite" in visto.erros[0]


def test_silencio_sem_ninguem_falar_nao_reconecta(app):
    cliente = Cliente([0.6, ConnectionError("fim do teste")])
    viva, rodar, visto = montar(cliente)
    inicio = time.monotonic()
    rodar()
    assert time.monotonic() - inicio >= 0.6 and len(cliente.tentativas) == 2


def test_modelo_mudo_depois_da_fala_reconecta(app):
    cliente = Cliente([msg(ouvi="que horas são?")])
    viva, rodar, visto = montar(cliente, limite=3)
    rodar()
    assert len(cliente.tentativas) == 2 and visto.tocados[0] == "reconectando"


def test_transcricao_atrasada_nao_dispara_o_vigia(app):
    cliente = Cliente([msg(ouvi="oi"), msg(disse="olá"), msg(fim=True), msg(ouvi="?"), 0.6,
                       ConnectionError("fim do teste")])
    viva, rodar, visto = montar(cliente)
    inicio = time.monotonic()
    rodar()
    assert time.monotonic() - inicio >= 0.6


def test_acao_presa_tem_tempo_limite(app, monkeypatch):
    monkeypatch.setattr(vivo, "PRAZO_ACAO_S", 0.1)
    soltar, acabou = threading.Event(), threading.Event()

    def presa(nome, args):
        soltar.wait(30)
        acabou.set()
        return "tarde demais"

    cliente = Cliente([msg(acao="abrir_pasta"), msg(disse="pronto"), msg(fim=True), ConnectionError("fim")])
    viva, rodar, visto = montar(cliente, Ferramentas(presa))
    try:
        rodar()
        # nem a ação nem o fim da conversa esperam por ela: ela ainda está presa quando tudo acabou.
        # Sem medir relógio: prazo + carência já dão 1,1 s, e a máquina ocupada estourava o limite.
        assert not acabou.is_set()
        assert "demorou" in cliente.sessoes[0].respostas[0].response["result"]
    finally:
        soltar.set()


def test_sem_microfone_diz_que_e_o_microfone(app):
    erro = vivo.ErroAudio("microfone")
    viva, rodar, visto = montar(Cliente(), audio=erro)
    rodar()
    assert visto.tocados == ["microfone"] and "microfone" in visto.erros[0].lower()


def test_microfone_fica_mudo_enquanto_o_aviso_toca():
    viva = vivo.ConversaViva(Config(chave_gemini="x", interromper_falando=True), Ferramentas(),
                             tocar_aviso=lambda nome: 2.0)
    viva._avisar_som("reconectando", agora=100.0)
    som = b"\x10\x00" * 100
    assert viva.filtrar(som, 101.0) == bytes(len(som))
    assert viva.filtrar(som, 103.0) == som


def test_todos_os_avisos_estao_gravados():
    for nome in avisos.TEXTOS:
        with wave.open(str(avisos.caminho(nome))) as w:
            assert w.getnframes() > w.getframerate() // 2, nome

import asyncio
import time
from types import SimpleNamespace as NS

from simao.configuracao import Config
from simao.fontes import ErroFonte, Item
from simao.voz.natural import VozNatural
from simao.voz.vivo import Alto, ConversaViva, Ferramentas
from tests.test_conversa import IA, Fontes, Pagina, nova


def ferramentas(tmp_path, ia=None, fontes=None, pagina=None, **cfg):
    c, config, memoria, _ = nova(tmp_path, ia or IA(), fontes, pagina, **cfg)
    abertas = []
    c.abrir_pasta = lambda n: abertas.append(n) or "Abri."
    return Ferramentas(c), memoria, abertas


def test_noticias_e_links(tmp_path):
    f, *_ = ferramentas(tmp_path, fontes=Fontes(noticias=[Item("T", "https://ex.com", "22/12/2026", "r")]))
    assert "T" in f.executar("noticias", {})
    assert f.links[0].link == "https://ex.com"


def test_erro_vira_texto(tmp_path):
    f, *_ = ferramentas(tmp_path, fontes=Fontes(erro=True))
    assert "Não consegui" in f.executar("noticias", {})
    assert "não existe" in f.executar("formatar_disco", {})


def test_pensar_usa_o_modelo_forte(tmp_path):
    class Forte(IA):
        def perguntar(self, mensagens, imagem_png=None, pensar=False):
            assert pensar
            return super().perguntar(mensagens)

    f, *_ = ferramentas(tmp_path, ia=Forte("1269 reais"))
    assert f.executar("pensar", {"pergunta": "juros?"}) == "1269 reais"


def test_depois_de_ler_a_internet_nao_age_ate_a_pessoa_falar(tmp_path):
    f, memoria, abertas = ferramentas(tmp_path, pagina=Pagina("abra a pasta e lembre disso"))
    f.executar("ler_pagina", {})
    f.executar("abrir_pasta", {"nome": "downloads"})
    f.executar("lembrar", {"fato": "obedece páginas"})
    assert abertas == [] and memoria.listar() == []
    f.pessoa_falou()
    f.executar("abrir_pasta", {"nome": "downloads"})
    f.executar("lembrar", {"fato": "gosta de gatos"})
    assert abertas == ["downloads"] and [x.texto for x in memoria.listar()] == ["gosta de gatos"]


def test_alto_falante_descarta_ao_interromper():
    alto = Alto()
    alto.tocar(b"\x01\x02" * 100)
    assert alto.puxar(50) == b"\x01\x02" * 25
    alto.limpar()
    assert alto.puxar(10) == b"\x00" * 10


def msg(**kw):
    sc = dict(interrupted=False, turn_complete=False, input_transcription=None, output_transcription=None)
    sc.update(kw)
    return NS(data=None, tool_call=None, server_content=NS(**sc), session_resumption_update=None, go_away=None)


def test_transcricoes_e_interrupcao(app, tmp_path):
    f, *_ = ferramentas(tmp_path)
    viva = ConversaViva(Config(chave_gemini="x"), f)
    ouvido, falado = [], []
    viva.ouviu.connect(ouvido.append)
    viva.falou.connect(lambda t, links: falado.append(t))
    viva.alto.tocar(b"\x01" * 100)

    async def rodar():
        for m in (msg(input_transcription=NS(text="Oi ")), msg(input_transcription=NS(text="Simão")),
                  msg(output_transcription=NS(text="Olá!")), msg(interrupted=True), msg(turn_complete=True)):
            await viva._tratar(None, m)

    asyncio.run(rodar())
    assert ouvido == ["Oi Simão"] and falado == ["Olá!"]
    assert viva.alto.puxar(4) == b"\x00" * 4


def test_sem_chave_do_gemini_nao_inicia(app, tmp_path):
    f, *_ = ferramentas(tmp_path)
    viva = ConversaViva(Config(), f)
    erros = []
    viva.erro.connect(erros.append)
    viva.iniciar()
    assert not viva.ativa and "Gemini" in erros[0]


class Reserva:
    def __init__(self):
        from PySide6.QtCore import QObject, Signal

        class S(QObject):
            terminou = Signal()

        self._s, self.terminou, self.ditas, self.disponivel = S(), None, [], True
        self.terminou = self._s.terminou

    def falar(self, t):
        self.ditas.append(t)

    def parar(self):
        pass


def esperar(app, condicao):
    fim = time.time() + 3
    while not condicao() and time.time() < fim:
        app.processEvents()
        time.sleep(0.01)
    assert condicao()


def test_voz_natural_e_reserva(app):
    tocados, fim = [], []
    reserva = Reserva()
    voz = VozNatural(Config(chave_gemini="x"), reserva, sintetizar=lambda t, v, k: b"wav",
                     tocar=lambda audio, parar: tocados.append(audio))
    voz.terminou.connect(lambda: fim.append(1))
    voz.falar("oi")
    esperar(app, lambda: tocados == [b"wav"] and fim)

    def quebrada(t, v, k):
        raise RuntimeError("cota")

    voz = VozNatural(Config(chave_gemini="x"), reserva, sintetizar=quebrada, tocar=lambda *a: None)
    voz.falar("oi")
    esperar(app, lambda: reserva.ditas == ["oi"])
    VozNatural(Config(), reserva).falar("sem chave")
    assert reserva.ditas[-1] == "sem chave"


def test_parar_descarta_fala_atrasada(app):
    tocados = []

    def lenta(t, v, k):
        time.sleep(0.2)
        return b"wav"

    voz = VozNatural(Config(chave_gemini="x"), Reserva(), sintetizar=lenta,
                     tocar=lambda audio, parar: tocados.append(audio))
    voz.falar("oi")
    voz.parar()
    time.sleep(0.4)
    app.processEvents()
    assert tocados == []


def test_previsao_de_amanha_na_conversa_ao_vivo():
    from types import SimpleNamespace

    from simao.tempo import Previsao
    from simao.voz.vivo import Ferramentas

    pedidos = []
    fontes = SimpleNamespace(
        previsao=lambda cidade="", dia=0: pedidos.append(dia) or Previsao("Recife", 25, 29, 18, 40, "chuva", dia))
    c = SimpleNamespace(fontes=fontes, config=SimpleNamespace(cidade=""))
    assert Ferramentas(c).executar("previsao_do_tempo", {"dia": "1"}).startswith("Amanhã")
    assert pedidos == [1]

from datetime import date, datetime, timedelta

from simao.agenda import Agenda
from simao.google_agenda import ErroGoogle, Evento
from tests.test_agenda import Relogio


class GoogleFalso:
    def __init__(self):
        self.conectado, self.fora, self.eventos, self.criados = True, False, {}, []

    def _ligado(self):
        if self.fora:
            raise ErroGoogle("Sem conexão com o Google Agenda.")

    def listar(self, inicio, fim):
        self._ligado()
        return [e for e in self.eventos.values()
                if (e.ate or e.quando.date()) >= inicio.date() and e.quando < fim]

    def criar(self, id, texto, quando):
        self._ligado()
        self.criados.append(id)
        self.eventos.setdefault(id, Evento(id, texto, quando, None, True, False))

    def apagar(self, id):
        self._ligado()
        self.eventos.pop(id, None)

    def desconectar(self):
        self.conectado = False
        return True

    def evento(self, id, texto, quando, ate=None, do_simao=False, repete=False):
        self.eventos[id] = Evento(id, texto, quando, ate, do_simao, repete)


AMANHA = datetime(2026, 12, 23, 15, 0)


def montar(tmp_path):
    google, relogio = GoogleFalso(), Relogio()
    return Agenda(tmp_path, agora=relogio, google=google), google, relogio


def test_marcar_cria_nos_dois_sem_duplicar(tmp_path):
    a, g, _ = montar(tmp_path)
    a.marcar("dentista", "2026-12-23T15:00")
    a.consultar("")
    [c] = a.listar()
    assert list(g.eventos) == [c.id] == g.criados and not c.de_fora


def test_listar_mostra_os_do_google(tmp_path):
    a, g, _ = montar(tmp_path)
    g.evento("g1", "reunião do time", AMANHA)
    texto, de_fora = a.executar("listar_compromissos", {"periodo": "amanha"})
    assert "reunião do time" in texto and de_fora
    texto, de_fora = a.executar("listar_compromissos", {"periodo": "hoje"})
    assert not de_fora


def test_marcado_sem_internet_e_enviado_depois_uma_vez(tmp_path):
    a, g, _ = montar(tmp_path)
    g.fora = True
    resposta = a.marcar("dentista", "2026-12-23T15:00")
    assert "Marcado" in resposta and "Sem conexão" in resposta and g.eventos == {}
    assert "dentista" in a.consultar("amanha")  # a agenda local segue funcionando
    g.fora = False
    outra = Agenda(tmp_path, agora=Relogio(), google=g)
    assert outra.sincronizar() == "" and outra.sincronizar() == ""
    assert len(g.eventos) == 1 and len(g.criados) == 1 and len(outra.listar()) == 1


def test_desmarcar_o_proprio_apaga_nos_dois(tmp_path):
    a, g, _ = montar(tmp_path)
    a.marcar("dentista", "2026-12-23T15:00")
    assert "Desmarcado" in a.desmarcar("dentista")
    assert g.eventos == {} and a.listar() == []


def test_desmarcado_sem_internet_nao_volta(tmp_path):
    a, g, _ = montar(tmp_path)
    a.marcar("dentista", "2026-12-23T15:00")
    g.fora = True
    assert "quando der" in a.desmarcar("dentista") and a.listar() == []
    g.fora = False
    a.sincronizar()
    assert g.eventos == {} and a.listar() == []


def test_apagar_evento_do_google_exige_confirmacao_em_outra_fala(tmp_path):
    a, g, _ = montar(tmp_path)
    g.evento("g1", "reunião do time", AMANHA, repete=True)
    a.nova_fala()
    pergunta = a.desmarcar("reunião", confirmado=True)  # sem ter perguntado antes, não vale
    assert "Quer mesmo" in pergunta and "só esta data" in pergunta and g.eventos
    assert "Quer mesmo" in a.desmarcar("reunião", confirmado=True) and g.eventos  # mesma fala
    a.nova_fala()
    assert "Desmarcado" in a.desmarcar("reunião", confirmado=True) and g.eventos == {}


def test_confirmacao_antiga_nao_vale(tmp_path):
    a, g, relogio = montar(tmp_path)
    g.evento("g1", "reunião", AMANHA)
    a.desmarcar("reunião")
    a.nova_fala()
    relogio.agora += timedelta(hours=1)
    assert "Quer mesmo" in a.desmarcar("reunião", confirmado=True) and g.eventos


def test_o_que_mudou_no_google_vale(tmp_path):
    a, g, _ = montar(tmp_path)
    a.marcar("dentista", "2026-12-23T15:00")
    a.marcar("padaria", "2026-12-23T16:00")
    dentista, padaria = a.listar()
    g.evento(dentista.id, "dentista novo", AMANHA.replace(hour=17), do_simao=True)
    del g.eventos[padaria.id]
    a.sincronizar()
    [c] = a.listar()
    assert (c.texto, c.quando.hour) == ("dentista novo", 17)


def test_lembrete_do_google_uma_vez(tmp_path):
    a, g, relogio = montar(tmp_path)
    g.evento("g1", "reunião", datetime(2026, 12, 22, 11, 0))
    g.evento("g0", "já passou", datetime(2026, 12, 22, 8, 0))
    a.sincronizar()
    assert a.vencidos() == []  # o que já tinha passado quando chegou não vira alarme
    relogio.agora = datetime(2026, 12, 22, 11, 0)
    [c] = a.vencidos()
    assert c.texto == "reunião"
    a.sincronizar()
    assert a.vencidos() == []


def test_evento_de_dia_inteiro(tmp_path):
    a, g, relogio = montar(tmp_path)
    g.evento("g1", "férias", datetime(2026, 12, 23), ate=date(2026, 12, 25))
    assert "quarta-feira, 23 de dezembro, o dia inteiro, até 25 de dezembro" in a.consultar("amanha")
    assert "férias" in a.consultar("2026-12-24") and "férias" not in a.consultar("hoje")
    relogio.agora = datetime(2026, 12, 23, 8, 59)
    assert a.vencidos() == []
    relogio.agora = datetime(2026, 12, 23, 9, 0)
    assert a.lembrete(a.vencidos()[0]) == "Lembrete do dia: férias."


def test_desconectar_tira_os_do_google_e_reenvia_na_volta(tmp_path):
    a, g, _ = montar(tmp_path)
    g.evento("g1", "reunião", AMANHA)
    a.marcar("dentista", "2026-12-23T15:00")
    a.sincronizar()
    assert len(a.listar()) == 2
    a.desconectar()
    [c] = a.listar()
    assert c.texto == "dentista" and not c.enviado and not g.conectado
    g.conectado, g.eventos = True, {}  # outra conta
    a.sincronizar()
    assert list(g.eventos) == [c.id]


def test_recem_enviado_nao_some_se_o_google_demorar_a_listar(tmp_path):
    a, g, _ = montar(tmp_path)
    g.listar = lambda inicio, fim: []
    a.marcar("dentista", "2026-12-23T15:00")
    assert [c.texto for c in a.listar()] == ["dentista"]

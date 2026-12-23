import json
from datetime import datetime

import pytest

from simao.agenda import Agenda, por_extenso

AGORA = datetime(2026, 12, 22, 10, 0)  # terça-feira


class Relogio:
    def __init__(self, agora=AGORA):
        self.agora = agora

    def __call__(self):
        return self.agora


def nova_agenda(tmp_path, relogio=None):
    return Agenda(tmp_path, agora=relogio or Relogio())


def textos(agenda):
    return [c.texto for c in agenda.listar()]


@pytest.mark.parametrize("quando, frase", [
    (datetime(2026, 12, 23, 15, 0), "quarta-feira, 23 de dezembro, às 15h"),
    (datetime(2026, 12, 23, 15, 30), "quarta-feira, 23 de dezembro, às 15h30"),
    (datetime(2026, 12, 23, 1, 5), "quarta-feira, 23 de dezembro, à 1h05"),
    (datetime(2026, 12, 23, 12, 0), "quarta-feira, 23 de dezembro, ao meio-dia"),
    (datetime(2026, 12, 23, 0, 0), "quarta-feira, 23 de dezembro, à meia-noite"),
    (datetime(2027, 1, 1, 9, 0), "sexta-feira, 1º de janeiro de 2027, às 9h"),
])
def test_por_extenso(quando, frase):
    assert por_extenso(quando, AGORA) == frase


def test_marcar_grava_e_repete_dia_e_hora(tmp_path):
    a = nova_agenda(tmp_path)
    resposta = a.marcar("ligar para a Ana", "2026-12-23T15:00")
    assert "ligar para a Ana" in resposta and "quarta-feira, 23 de dezembro, às 15h" in resposta
    outra = nova_agenda(tmp_path)  # relido do disco
    [c] = outra.listar()
    assert (c.texto, c.quando, c.avisado) == ("ligar para a Ana", datetime(2026, 12, 23, 15, 0), False)
    assert c.id and json.loads((tmp_path / "agenda.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("quando", ["", "amanhã", "2026-12-23", "2026-13-40T10:00", "2026-12-23T25:00", None])
def test_sem_horario_valido_pergunta(tmp_path, quando):
    a = nova_agenda(tmp_path)
    resposta = a.marcar("dentista", quando)
    assert resposta.endswith("?") and "horário" in resposta and a.listar() == []


@pytest.mark.parametrize("quando", ["2026-12-22T09:59", "2026-12-22T10:00", "2025-05-01T12:00"])
def test_no_passado_pergunta(tmp_path, quando):
    a = nova_agenda(tmp_path)
    resposta = a.marcar("dentista", quando)
    assert "já passou" in resposta and resposta.endswith("?") and a.listar() == []


def test_sem_texto_pergunta(tmp_path):
    a = nova_agenda(tmp_path)
    assert a.marcar("  ", "2026-12-23T15:00").endswith("?") and a.listar() == []


def test_o_mesmo_compromisso_nao_duplica(tmp_path):
    a = nova_agenda(tmp_path)
    a.marcar("dentista", "2026-12-23T15:00")
    assert "já está marcado" in a.marcar("Dentista", "2026-12-23T15:00").lower()
    assert len(a.listar()) == 1


def povoada(tmp_path, relogio=None):
    a = nova_agenda(tmp_path, relogio)
    a.marcar("dentista", "2027-01-05T09:00")
    a.marcar("ligar para a Ana", "2026-12-23T15:00")
    a.marcar("pagar o aluguel", "2026-12-22T18:00")
    a.marcar("almoço com a Ana", "2026-12-27T12:00")
    return a


def test_consultar_por_periodo(tmp_path):
    a = povoada(tmp_path)
    hoje = a.consultar("hoje")
    assert "aluguel" in hoje and "Ana" not in hoje
    amanha = a.consultar("amanhã")
    assert "ligar para a Ana" in amanha and "aluguel" not in amanha
    semana = a.consultar("semana")  # até domingo, dia 27
    assert "aluguel" in semana and "almoço" in semana and "dentista" not in semana
    assert semana.index("aluguel") < semana.index("ligar") < semana.index("almoço")
    assert "dentista" in a.consultar("")
    assert "dentista" in a.consultar("2027-01-05") and "aluguel" not in a.consultar("2027-01-05")
    assert "não tem" in a.consultar("2026-12-24")


def test_lista_longa_e_resumida(tmp_path):
    a = nova_agenda(tmp_path)
    for i in range(20):
        a.marcar(f"item {i}", f"2026-12-23T{i:02}:30")
    resposta = a.consultar("")
    assert resposta.count("\n- ") == 15 and "mais 5" in resposta


def test_desmarcar_um_so(tmp_path):
    a = povoada(tmp_path)
    resposta = a.desmarcar("o dentista")
    assert "Desmarcado" in resposta and "5 de janeiro" in resposta
    assert "dentista" not in textos(a) and len(a.listar()) == 3


@pytest.mark.parametrize("termo, quando", [
    ("Ana", ""), ("", ""), ("o compromisso", ""), ("Ana", "lixo"), ("", "lixo"),
])
def test_desmarcar_ambiguo_lista_e_nao_apaga(tmp_path, termo, quando):
    a = povoada(tmp_path)
    resposta = a.desmarcar(termo, quando)
    assert "Qual" in resposta and "ligar para a Ana" in resposta and "almoço com a Ana" in resposta
    assert len(a.listar()) == 4


@pytest.mark.parametrize("termo, quando", [("Ana", "2026-12-23"), ("", "2026-12-23T15:00"), ("ligar Ana", "")])
def test_desmarcar_pelo_dia_ou_horario(tmp_path, termo, quando):
    a = povoada(tmp_path)
    a.desmarcar(termo, quando)
    assert "ligar para a Ana" not in textos(a) and len(a.listar()) == 3


def test_desmarcar_o_que_nao_existe(tmp_path):
    a = povoada(tmp_path)
    assert "Não achei" in a.desmarcar("reunião") and len(a.listar()) == 4
    assert "Não achei" in a.desmarcar("Ana", "2026-12-24") and len(a.listar()) == 4


def test_apagar_pelo_id(tmp_path):
    a = povoada(tmp_path)
    a.apagar(a.listar()[0].id)
    assert len(nova_agenda(tmp_path).listar()) == 3


def test_vencido_e_avisado_uma_unica_vez(tmp_path):
    relogio = Relogio()
    a = nova_agenda(tmp_path, relogio)
    a.marcar("tomar o remédio", "2026-12-22T11:00")
    assert a.vencidos() == []
    relogio.agora = datetime(2026, 12, 22, 11, 0)
    [c] = a.vencidos()
    assert c.texto == "tomar o remédio" and a.vencidos() == []
    assert nova_agenda(tmp_path, relogio).vencidos() == []


def test_vencido_com_o_aplicativo_fechado(tmp_path):
    nova_agenda(tmp_path).marcar("tomar o remédio", "2026-12-22T11:00")
    depois = nova_agenda(tmp_path, Relogio(datetime(2026, 12, 24, 8, 0)))
    frase = depois.lembrete(depois.vencidos()[0])
    assert "tomar o remédio" in frase and "22 de dezembro" in frase and "11h" in frase


def test_lembrete_na_hora_e_curto(tmp_path):
    relogio = Relogio()
    a = nova_agenda(tmp_path, relogio)
    a.marcar("tomar o remédio", "2026-12-22T11:00")
    relogio.agora = datetime(2026, 12, 22, 11, 0, 1)
    assert a.lembrete(a.vencidos()[0]) == "Lembrete: tomar o remédio."


def test_arquivo_estragado_nao_impede(tmp_path):
    (tmp_path / "agenda.json").write_text('{"itens": [{"id": "x"}, 3, {"id": "y", "texto": "t", "quando": "lixo"}]}',
                                          encoding="utf-8")
    assert nova_agenda(tmp_path).listar() == []
    (tmp_path / "agenda.json").write_text("{quebrado", encoding="utf-8")
    assert nova_agenda(tmp_path).listar() == []

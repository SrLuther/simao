import base64
import hashlib
import http.client
import json
import threading
from datetime import date, datetime
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
import requests

from simao import windows
from simao.google_agenda import ESCOPO, ErroGoogle, GoogleAgenda


class Resposta:
    def __init__(self, status=200, dados=None):
        self.status_code, self._dados = status, dados or {}

    def json(self):
        return self._dados


class Http:
    def __init__(self, *respostas):
        self.respostas, self.pedidos = list(respostas), []

    def request(self, metodo, url, **kw):
        self.pedidos.append((metodo, url, kw))
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


TOKENS = {"access_token": "acesso-1", "refresh_token": "renova-secreto", "expires_in": 3600, "scope": ESCOPO}


def navegador(**retorno):
    """Faz o papel da pessoa no navegador: devolve o código ao endereço local."""
    visto = {}

    def abrir(url):
        pedido = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        visto.update(pedido)
        volta = urlsplit(pedido["redirect_uri"])

        def chamar():
            for consulta in ({"state": "errado", "code": "intruso"},
                             {"state": pedido["state"], **(retorno or {"code": "codigo-1"})}):
                c = http.client.HTTPConnection(volta.hostname, volta.port, timeout=5)
                c.request("GET", "/?" + urlencode(consulta))
                c.getresponse().read()
                c.close()

        threading.Thread(target=chamar, daemon=True).start()

    return abrir, visto


def conectada(tmp_path, *respostas):
    abrir, _ = navegador()
    h = Http(Resposta(200, TOKENS), *respostas)
    g = GoogleAgenda(tmp_path, http=h, abrir_navegador=abrir)
    g.conectar("meu-id", "meu-segredo")
    h.pedidos.clear()
    return g, h


def test_dpapi_ida_e_volta():
    cifrado = windows.proteger(b"muito secreto")
    assert b"muito secreto" not in cifrado and windows.desproteger(cifrado) == b"muito secreto"


def test_conectar_usa_pkce_state_e_guarda_protegido(tmp_path):
    abrir, visto = navegador()
    h = Http(Resposta(200, TOKENS))
    g = GoogleAgenda(tmp_path, http=h, abrir_navegador=abrir)
    assert not g.conectado
    g.conectar(" meu-id ", " meu-segredo ")
    assert g.conectado
    assert visto["redirect_uri"].startswith("http://127.0.0.1:") and visto["scope"] == ESCOPO
    assert visto["code_challenge_method"] == "S256" and visto["response_type"] == "code"
    troca = h.pedidos[0][2]["data"]
    assert troca["code"] == "codigo-1" and troca["client_id"] == "meu-id"
    resumo = base64.urlsafe_b64encode(hashlib.sha256(troca["code_verifier"].encode()).digest())
    assert resumo.decode().rstrip("=") == visto["code_challenge"]
    guardado = (tmp_path / "google.json").read_text(encoding="utf-8")
    for segredo in ("meu-segredo", "renova-secreto", "acesso-1", "meu-id"):
        assert segredo not in guardado
    assert GoogleAgenda(tmp_path, http=Http()).conectado


@pytest.mark.parametrize("retorno, tokens, trecho", [
    ({"error": "access_denied"}, TOKENS, "não autorizou"),
    ({"code": "c"}, {**TOKENS, "scope": "openid"}, "permissão"),
])
def test_autorizacao_recusada(tmp_path, retorno, tokens, trecho):
    abrir, _ = navegador(**retorno)
    g = GoogleAgenda(tmp_path, http=Http(Resposta(200, tokens)), abrir_navegador=abrir)
    with pytest.raises(ErroGoogle, match=trecho):
        g.conectar("id", "segredo")
    assert not g.conectado and not (tmp_path / "google.json").exists()


def test_conectar_desiste(tmp_path):
    g = GoogleAgenda(tmp_path, http=Http(), abrir_navegador=lambda url: None)
    with pytest.raises(ErroGoogle):
        g.conectar("id", "segredo", espera_s=0.3)
    with pytest.raises(ErroGoogle, match="ID"):
        g.conectar("", "")


def test_token_vencido_avisa_sem_vazar_nada(tmp_path):
    conectada(tmp_path)
    h = Http(Resposta(400, {"error": "invalid_grant", "error_description": "renova-secreto"}))
    g = GoogleAgenda(tmp_path, http=h)  # aberto de novo: precisa renovar o acesso
    with pytest.raises(ErroGoogle, match="venceu") as erro:
        g.listar(datetime(2026, 12, 22), datetime(2027, 1, 1))
    assert "secreto" not in str(erro.value)


def test_sem_internet(tmp_path):
    g, _ = conectada(tmp_path, requests.ConnectionError("https://x?token=renova-secreto"))
    with pytest.raises(ErroGoogle, match="Sem conexão") as erro:
        g.apagar("abc")
    assert "secreto" not in str(erro.value) and erro.value.__cause__ is None


def test_listar_com_paginas_dia_inteiro_e_repeticao(tmp_path):
    pagina1 = {"nextPageToken": "p2", "items": [
        {"id": "a", "summary": "Reunião\ncom o time", "start": {"dateTime": "2026-12-23T15:00:00-03:00"},
         "end": {"dateTime": "2026-12-23T16:00:00-03:00"}},
        {"id": "x", "status": "cancelled"},
        {"id": "w", "eventType": "workingLocation", "start": {"date": "2026-12-23"}, "end": {"date": "2026-12-24"}},
    ]}
    pagina2 = {"items": [
        {"id": "b_20261224", "recurringEventId": "b", "start": {"date": "2026-12-24"}, "end": {"date": "2026-12-27"},
         "extendedProperties": {"private": {"simao": "1"}}},
    ]}
    g, h = conectada(tmp_path, Resposta(200, pagina1), Resposta(200, pagina2))
    a, b = g.listar(datetime(2026, 12, 22), datetime(2027, 3, 22))
    local = datetime.fromisoformat("2026-12-23T15:00:00-03:00").astimezone().replace(tzinfo=None)
    assert (a.id, a.texto, a.quando, a.ate, a.do_simao, a.repete) == ("a", "Reunião com o time", local,
                                                                      None, False, False)
    assert (b.texto, b.quando, b.ate, b.do_simao, b.repete) == ("(sem título)", datetime(2026, 12, 24),
                                                                date(2026, 12, 26), True, True)
    consulta = h.pedidos[0][2]["params"]
    assert consulta["singleEvents"] == "true" and consulta["timeMin"][19:]  # com fuso
    assert h.pedidos[1][2]["params"]["pageToken"] == "p2"
    assert h.pedidos[0][2]["headers"]["Authorization"] == "Bearer acesso-1"


def test_criar_com_o_mesmo_id_nao_duplica(tmp_path):
    g, h = conectada(tmp_path, Resposta(200), Resposta(409))
    g.criar("abc123", "dentista", datetime(2026, 12, 23, 15, 0))
    g.criar("abc123", "dentista", datetime(2026, 12, 23, 15, 0))
    corpo = h.pedidos[0][2]["json"]
    assert corpo["id"] == "abc123" and corpo["summary"] == "dentista" and "recurrence" not in corpo
    assert corpo["start"]["dateTime"].startswith("2026-12-23T15:00:00") and len(corpo["start"]["dateTime"]) == 25
    assert corpo["extendedProperties"]["private"]["simao"] == "1"


def test_apagar_o_que_ja_sumiu_nao_e_erro(tmp_path):
    g, h = conectada(tmp_path, Resposta(204), Resposta(404), Resposta(410), Resposta(500))
    for _ in range(3):
        g.apagar("abc")
    with pytest.raises(ErroGoogle, match="500"):
        g.apagar("abc")
    assert h.pedidos[0][0] == "DELETE" and h.pedidos[0][1].endswith("/abc")


def test_acesso_recusado_renova_uma_vez(tmp_path):
    g, h = conectada(tmp_path, Resposta(401), Resposta(200, {"access_token": "acesso-2", "expires_in": 3600}),
                     Resposta(204))
    g.apagar("abc")
    assert h.pedidos[-1][2]["headers"]["Authorization"] == "Bearer acesso-2"


@pytest.mark.parametrize("revogacao", [Resposta(200), requests.ConnectionError()])
def test_desconectar_revoga_e_apaga(tmp_path, revogacao):
    g, h = conectada(tmp_path, revogacao)
    revogou = g.desconectar()
    assert revogou == isinstance(revogacao, Resposta)
    assert not g.conectado and not (tmp_path / "google.json").exists()
    assert h.pedidos[0][2]["data"] == {"token": "renova-secreto"}


def test_arquivo_de_outra_conta_do_windows(tmp_path):
    (tmp_path / "google.json").write_text(json.dumps({"segredos": "bGl4bw=="}), encoding="utf-8")
    assert not GoogleAgenda(tmp_path, http=Http()).conectado

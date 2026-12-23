"""Ligação com o Google Agenda: autorização pelo navegador e as três chamadas usadas (listar, criar, apagar).

Nenhuma mensagem de erro daqui leva endereço, resposta do Google, token ou segredo.
"""
import base64
import hashlib
import json
import secrets
import threading
import time
import webbrowser
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlencode, urlsplit

import requests

from . import windows
from .configuracao import gravar_json, ler_json

# o mais restrito que ainda lista, cria e apaga eventos da agenda principal
ESCOPO = "https://www.googleapis.com/auth/calendar.events.owned"
AUTORIZAR = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
REVOGAR = "https://oauth2.googleapis.com/revoke"
EVENTOS = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
VENCIDO = "A autorização do Google venceu. Em Configurações, desconecte e conecte o Google Agenda de novo."
SEM_CONEXAO = "Sem conexão com o Google Agenda."


class ErroGoogle(Exception):
    pass


@dataclass
class Evento:
    id: str
    texto: str
    quando: datetime  # hora local; meia-noite se for de dia inteiro
    ate: date | None  # último dia, só nos de dia inteiro
    do_simao: bool
    repete: bool


def _local(texto: str) -> datetime:
    return datetime.fromisoformat(texto).astimezone().replace(tzinfo=None, second=0, microsecond=0)


def _evento(item: dict) -> Evento | None:
    if item.get("status") == "cancelled" or item.get("eventType") == "workingLocation":
        return None
    try:
        inicio, fim, ate = item["start"], item["end"], None
        if "date" in inicio:
            quando = datetime.fromisoformat(inicio["date"])
            ate = max(date.fromisoformat(fim["date"]) - timedelta(days=1), quando.date())  # o fim vem exclusivo
        else:
            quando = _local(inicio["dateTime"])
        texto = " ".join(str(item.get("summary") or "").split())[:200] or "(sem título)"
        marca = item.get("extendedProperties", {}).get("private", {}).get("simao")
        return Evento(str(item["id"]), texto, quando, ate, marca == "1", bool(item.get("recurringEventId")))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _esperar_codigo(montar_url, abrir_navegador, estado: str, parar, espera_s: float) -> tuple[str, str]:
    """Abre o navegador e espera a volta em 127.0.0.1. Devolve (código, endereço de retorno)."""
    achado, chegou = {}, threading.Event()

    class Retorno(BaseHTTPRequestHandler):
        timeout = 5

        def do_GET(self):
            consulta = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
            vale = secrets.compare_digest(consulta.get("state", "").encode(), estado.encode())
            self.send_response(200 if vale else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            aviso = "Pronto! Pode fechar esta aba e voltar para o Simão." if vale else "Pedido não reconhecido."
            self.wfile.write(f"<meta charset=utf-8><p>{aviso}</p>".encode())
            if vale:
                achado.update(consulta)
                chegou.set()

        def log_message(self, *args):  # o endereço traz o código de autorização
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Retorno) as servidor:
        servidor.daemon_threads = True
        retorno = f"http://127.0.0.1:{servidor.server_address[1]}"
        threading.Thread(target=servidor.serve_forever, args=(0.1,), daemon=True).start()
        try:
            abrir_navegador(montar_url(retorno))
            limite = time.monotonic() + espera_s
            while not chegou.wait(0.1):
                if time.monotonic() > limite or (parar is not None and parar.is_set()):
                    raise ErroGoogle("A conexão com o Google não foi concluída. Tente de novo.")
        finally:
            servidor.shutdown()
    if not achado.get("code"):
        raise ErroGoogle("Você não autorizou o acesso ao Google Agenda.")
    return achado["code"], retorno


class GoogleAgenda:
    def __init__(self, pasta: Path, http=None, abrir_navegador=webbrowser.open):
        self._arquivo = Path(pasta) / "google.json"
        self._http, self._abrir = http or requests.Session(), abrir_navegador
        self._acesso, self._vence = "", 0.0
        try:  # protegido pelo Windows: só esta conta, neste computador, consegue ler
            cifrado = base64.b64decode(ler_json(self._arquivo, {})["segredos"])
            self._dados = json.loads(windows.desproteger(cifrado))
        except (KeyError, TypeError, ValueError, OSError):
            self._dados = None

    @property
    def conectado(self) -> bool:
        return self._dados is not None

    def _enviar(self, metodo: str, url: str, **kw):
        try:
            return self._http.request(metodo, url, timeout=15, **kw)
        except requests.RequestException:
            raise ErroGoogle(SEM_CONEXAO) from None  # a original pode trazer o token no endereço

    def _pedir_token(self, dados: dict) -> dict:
        r = self._enviar("POST", TOKEN, data=dados)
        try:
            corpo = r.json()
        except ValueError:
            corpo = {}
        if r.status_code == 200 and corpo.get("access_token"):
            self._acesso = corpo["access_token"]
            self._vence = time.monotonic() + int(corpo.get("expires_in", 3600)) - 60
            return corpo
        if corpo.get("error") == "invalid_grant":
            raise ErroGoogle(VENCIDO)
        if corpo.get("error") in ("invalid_client", "unauthorized_client"):
            raise ErroGoogle("O Google não aceitou o ID ou o segredo do cliente. Confira os dois.")
        raise ErroGoogle(f"O Google não liberou o acesso (código {r.status_code}).")

    def conectar(self, cliente: str, segredo: str, parar: threading.Event | None = None, espera_s: float = 180):
        cliente, segredo = cliente.strip(), segredo.strip()
        if not cliente or not segredo:
            raise ErroGoogle("Cole o ID do cliente e o segredo do cliente.")
        verificador, estado = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
        desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).decode().rstrip("=")

        def url(retorno):
            return AUTORIZAR + "?" + urlencode({
                "client_id": cliente, "redirect_uri": retorno, "response_type": "code", "scope": ESCOPO,
                "state": estado, "code_challenge": desafio, "code_challenge_method": "S256",
                "access_type": "offline", "prompt": "consent"})

        codigo, retorno = _esperar_codigo(url, self._abrir, estado, parar, espera_s)
        corpo = self._pedir_token({"client_id": cliente, "client_secret": segredo, "code": codigo,
                                   "code_verifier": verificador, "redirect_uri": retorno,
                                   "grant_type": "authorization_code"})
        if ESCOPO not in str(corpo.get("scope", "")).split() or not corpo.get("refresh_token"):
            self._acesso = ""
            raise ErroGoogle("Faltou a permissão de ver e editar eventos. Conecte de novo e marque a caixa.")
        dados = {"cliente": cliente, "segredo": segredo, "renovacao": corpo["refresh_token"]}
        cifrado = windows.proteger(json.dumps(dados).encode())
        gravar_json(self._arquivo, {"segredos": base64.b64encode(cifrado).decode()})
        self._dados = dados

    def desconectar(self) -> bool:
        """Apaga o que está guardado. False se o Google não pôde ser avisado."""
        revogou = False
        if self._dados:
            try:
                r = self._enviar("POST", REVOGAR, data={"token": self._dados["renovacao"]})
                revogou = r.status_code == 200
            except ErroGoogle:
                pass
        self._arquivo.unlink(missing_ok=True)
        self._dados, self._acesso, self._vence = None, "", 0.0
        return revogou

    def _chamar(self, metodo: str, url: str, aceitos=(200,), **kw):
        for tentativa in (1, 2):
            dados = self._dados
            if not dados:
                raise ErroGoogle("O Google Agenda não está conectado.")
            if not self._acesso or time.monotonic() >= self._vence:
                self._pedir_token({"client_id": dados["cliente"], "client_secret": dados["segredo"],
                                   "refresh_token": dados["renovacao"], "grant_type": "refresh_token"})
            r = self._enviar(metodo, url, headers={"Authorization": f"Bearer {self._acesso}"}, **kw)
            if r.status_code != 401 or tentativa == 2:
                break
            self._acesso = ""
        if r.status_code not in aceitos:
            raise ErroGoogle(f"O Google Agenda recusou o pedido (código {r.status_code}). "
                             "Veja se a API do Google Agenda está ativada no seu projeto.")
        return r

    def listar(self, inicio: datetime, fim: datetime) -> list[Evento]:
        """Eventos da agenda principal; os que se repetem vêm um por data."""
        params = {"timeMin": inicio.astimezone().isoformat(), "timeMax": fim.astimezone().isoformat(),
                  "singleEvents": "true", "orderBy": "startTime", "maxResults": 250}
        eventos = []
        while True:
            try:
                corpo = self._chamar("GET", EVENTOS, params=dict(params)).json()
            except ValueError:
                raise ErroGoogle("O Google Agenda respondeu de um jeito inesperado.") from None
            eventos += [e for e in map(_evento, corpo.get("items", [])) if e]
            if not corpo.get("nextPageToken"):
                return eventos
            params["pageToken"] = corpo["nextPageToken"]

    def criar(self, id: str, texto: str, quando: datetime) -> None:
        """O id é o do compromisso: mandar de novo não duplica (o Google responde 409)."""
        corpo = {"id": id, "summary": texto,
                 "start": {"dateTime": quando.astimezone().isoformat()},
                 "end": {"dateTime": (quando + timedelta(minutes=30)).astimezone().isoformat()},
                 "extendedProperties": {"private": {"simao": "1"}}}
        self._chamar("POST", EVENTOS, aceitos=(200, 409), json=corpo)

    def apagar(self, id: str) -> None:
        self._chamar("DELETE", f"{EVENTOS}/{quote(id, safe='')}", aceitos=(200, 204, 404, 410))

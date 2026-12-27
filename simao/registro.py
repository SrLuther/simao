"""Registro do que deu errado, em %APPDATA%\\Simao\\simao.log, sem chaves nem dados pessoais."""
import logging
import re
import sys
import threading
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAXIMO_POR_REGISTRO = 4000
_PADROES = [(re.compile(p, re.IGNORECASE), troca) for p, troca in (
    (r"AIza[\w\-]{20,}", "[chave]"),
    (r"\bAQ\.[\w\-]{20,}", "[chave]"),
    (r"nvapi-[\w\-]{10,}", "[chave]"),
    (r"ya29\.[\w\-.]+", "[token]"),
    (r"\b1//[\w\-]{20,}", "[token]"),
    (r"GOCSPX-[\w\-]+", "[segredo]"),
    (r"(Bearer\s+)[^\s'\",}]+", r"\1[chave]"),
    (r"(x-goog-api-key['\":\s]+)[^\s'\",}]+", r"\1[chave]"),
    (r"([?&](?:key|token|access_token|handle)=)[^&\s'\"]+", r"\1[chave]"),
    (r"((?:client_secret|refresh_token|access_token|api[_-]?key|password|senha|authorization)"
     r"[\"']?\s*[:=]\s*[\"']?(?:Basic\s+|Bearer\s+)?)[^\s\"',}&]+", r"\1[segredo]"),
    (r"(?<![\w.+\-])[\w.+\-]+@[\w\-]+\.[\w.\-]+", "[e-mail]"),
    (r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "[cpf]"),
    (r"(?:\(\d{2}\)\s?)?\b9\d{4}-\d{4}\b", "[telefone]"),
    (r"(?<![\w\-.])[\w\-]+(?:\.[\w\-]+)*\.ts\.net", "[máquina].ts.net"),
    (r"([A-Z]:[\\/]+Users[\\/]+)[^\\/\s\"']+", r"\1[usuario]"),
)]
_conhecidos: set[str] = set()
_raiz = logging.getLogger("simao")
_raiz.addHandler(logging.NullHandler())
_ganchos = None


def esconder(*valores: str):
    """Chaves configuradas: apagadas do log qualquer que seja o formato."""
    _conhecidos.update(v.strip() for v in valores if len(v.strip()) >= 6)


def limpar(texto: str) -> str:
    for valor in _conhecidos:
        texto = texto.replace(valor, "[chave]")
    texto = texto.replace(str(Path.home()), "~")
    for padrao, troca in _PADROES:
        texto = padrao.sub(troca, texto)
    return texto


def resumo(erro: BaseException) -> str:
    """Tipo e código, sem a mensagem: ela pode repetir o que a pessoa disse ou escreveu."""
    for nome in ("code", "status_code", "winerror", "errno"):
        codigo = getattr(erro, nome, None)
        if isinstance(codigo, int):
            return f"{type(erro).__name__} codigo={codigo}"
    return type(erro).__name__


class _Limpo(logging.Formatter):
    def format(self, registro):
        # corta antes (para limpar rápido) e depois (o que sobra depois do corte já está limpo)
        texto = limpar(super().format(registro)[:2 * MAXIMO_POR_REGISTRO])
        return texto[:MAXIMO_POR_REGISTRO]

    def formatException(self, exc_info):
        """Onde quebrou e de que tipo foi; nunca a mensagem da exceção."""
        _, erro, rastro = exc_info
        linhas = ["".join(traceback.format_tb(rastro)).rstrip()]
        vistos = set()
        while erro and id(erro) not in vistos:
            vistos.add(id(erro))
            linhas.append(resumo(erro))
            erro = erro.__cause__ or (None if erro.__suppress_context__ else erro.__context__)
        return "\n".join(linhas)


class _Arquivo(RotatingFileHandler):
    def doRollover(self):
        try:
            super().doRollover()
        except OSError:
            pass  # outro programa está com o arquivo aberto: segue no mesmo e gira depois


def _solto(tipo, erro, rastro):
    _raiz.error("erro não tratado", exc_info=(tipo, erro, rastro))


def iniciar(pasta: Path, maximo: int = 500_000, copias: int = 3):
    global _ganchos
    encerrar()
    try:
        arquivo = _Arquivo(Path(pasta) / "simao.log", maxBytes=maximo, backupCount=copias,
                           encoding="utf-8")
    except OSError:
        return  # sem log o Simão funciona igual
    arquivo.setFormatter(_Limpo("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    _raiz.addHandler(arquivo)
    _raiz.setLevel(logging.INFO)
    _raiz.propagate = False
    _ganchos = sys.excepthook, threading.excepthook
    sys.excepthook = _solto
    threading.excepthook = lambda a: _solto(a.exc_type, a.exc_value, a.exc_traceback)


def encerrar():
    global _ganchos
    for h in list(_raiz.handlers):
        if isinstance(h, RotatingFileHandler):
            _raiz.removeHandler(h)
            h.close()
    _raiz.propagate = True
    if _ganchos:
        sys.excepthook, threading.excepthook = _ganchos
        _ganchos = None

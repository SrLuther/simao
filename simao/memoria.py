"""O que o Simão aprendeu sobre o usuário, guardado só no computador."""
import re
import unicodedata
import uuid
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from .configuracao import gravar_json, ler_json

_SENSIVEL = re.compile(
    r"\b(senhas?|pin|cpf|rg|cnpj|cnh|passaporte|cart[ãa]o|cvv|ag[êe]ncia|conta corrente|"
    r"chave pix|pix|token|chave de api|api key)\b|(\d[ .\-/]?){8,}",
    re.IGNORECASE)


def sensivel(texto: str) -> bool:
    return bool(_SENSIVEL.search(texto))


# Comparar fatos é propositalmente conservador: na dúvida, são dois fatos.
_PALAVRAS = re.compile(r"\w+(?:[.,:/]\d+)*|[+#%$&@°*=<>-]")  # pontuação de frase some; C++, C# e 2,5 ficam
_SUJEITO = re.compile(r"^(eu|[oa] usu[áa]ri[oa])\s+")
# só estes verbos, e só quando abrem a frase: "gosto de café" é o mesmo que "gosta de café"
_TERCEIRA = {"gosto": "gosta", "adoro": "adora", "amo": "ama", "odeio": "odeia", "detesto": "detesta",
             "prefiro": "prefere", "tenho": "tem", "moro": "mora", "trabalho": "trabalha", "estudo": "estuda",
             "uso": "usa", "quero": "quer", "bebo": "bebe", "torço": "torce", "torco": "torce", "sou": "é"}
# sem o acento vira outra palavra: aqui o acento tem de bater
_ACENTO_MUDA = {"a", "e", "o", "da", "de", "do", "la", "no", "pais", "avo", "coco", "esta", "sabia", "secretaria"}


def _sem_acento(palavra: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", palavra) if not unicodedata.combining(c))


def _palavras(texto: str) -> list[str]:
    frase = _SUJEITO.sub("", unicodedata.normalize("NFC", " ".join(texto.split()).casefold()))
    palavras = _PALAVRAS.findall(frase)
    verbo = 1 if palavras[:1] in (["não"], ["nao"]) else 0
    if len(palavras) > verbo:
        palavras[verbo] = _TERCEIRA.get(palavras[verbo], palavras[verbo])
    return palavras


def _mesma_palavra(a: str, b: str) -> bool:
    """Iguais, ou uma é a outra digitada sem acento. "avó" e "avô" continuam diferentes."""
    if a == b:
        return True
    base = _sem_acento(a)
    return base == _sem_acento(b) and base in (a, b) and base not in _ACENTO_MUDA


def mesmo_fato(um: str, outro: str) -> bool:
    a, b = _palavras(um), _palavras(outro)
    return bool(a) and len(a) == len(b) and all(map(_mesma_palavra, a, b))


@dataclass
class Fato:
    id: str
    texto: str
    data: str


class Memoria:
    def __init__(self, pasta: Path):
        self._arquivo = Path(pasta) / "memoria.json"
        dados = ler_json(self._arquivo, [])
        try:
            self._fatos = [Fato(**d) for d in dados]
        except TypeError:
            self._fatos = []

    def _gravar(self):
        gravar_json(self._arquivo, [asdict(f) for f in self._fatos])

    def listar(self) -> list[Fato]:
        return list(self._fatos)

    def conhece(self, texto: str) -> bool:
        return any(mesmo_fato(f.texto, texto) for f in self._fatos)

    def adicionar(self, texto: str) -> Fato | None:
        texto = " ".join(texto.split())
        if not texto or self.conhece(texto) or sensivel(texto):
            return None
        fato = Fato(uuid.uuid4().hex, texto, date.today().isoformat())
        self._fatos.append(fato)
        try:
            self._gravar()
        except OSError:
            self._fatos.remove(fato)  # não fingir que sabe o que não foi para o disco
            raise
        return fato

    def corrigir(self, id: str, texto: str) -> None:
        texto = " ".join(texto.split())
        if not texto or sensivel(texto):
            return
        for fato in self._fatos:
            if fato.id == id:
                fato.texto = texto
        self._gravar()

    def apagar(self, id: str) -> None:
        self._fatos = [f for f in self._fatos if f.id != id]
        self._gravar()

    def apagar_tudo(self) -> None:
        self._fatos = []
        self._gravar()

    def para_prompt(self, limite: int = 2000) -> str:
        linhas, total = [], 0
        for fato in reversed(self._fatos):
            linha = f"- {fato.texto}"
            if total + len(linha) + 1 > limite:
                break
            linhas.append(linha)
            total += len(linha) + 1
        return "\n".join(linhas)

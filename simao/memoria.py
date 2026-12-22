"""O que o Simão aprendeu sobre o usuário, guardado só no computador."""
import re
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

    def adicionar(self, texto: str) -> Fato | None:
        texto = " ".join(texto.split())
        repetido = any(f.texto.casefold() == texto.casefold() for f in self._fatos)
        if not texto or repetido or sensivel(texto):
            return None
        fato = Fato(uuid.uuid4().hex, texto, date.today().isoformat())
        self._fatos.append(fato)
        self._gravar()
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

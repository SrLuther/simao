"""Compromissos do usuário, guardados no computador (e, se ligado, também no Google Agenda)."""
import re
import threading
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from .configuracao import gravar_json, ler_json

ACOES = ("marcar_compromisso", "listar_compromissos", "desmarcar_compromisso")
_DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
_MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
          "outubro", "novembro", "dezembro")
_COM_HORA = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d")
_SEM_PESO = set("a o as os e de da do das dos em no na um uma com para pra meu minha "
                "compromisso lembrete agenda".split())
_MAXIMO_NA_LISTA = 15


@dataclass
class Compromisso:
    id: str
    texto: str
    quando: datetime  # hora local
    avisado: bool = False


def por_extenso(quando: datetime, agora: datetime) -> str:
    dia = "1º" if quando.day == 1 else quando.day
    ano = f" de {quando.year}" if quando.year != agora.year else ""
    hora, minuto = quando.hour, quando.minute
    if not minuto and hora in (0, 12):
        horario = "ao meio-dia" if hora else "à meia-noite"
    else:
        horario = f"{'à' if hora < 2 else 'às'} {hora}h" + (f"{minuto:02}" if minuto else "")
    return f"{_DIAS[quando.weekday()]}, {dia} de {_MESES[quando.month - 1]}{ano}, {horario}"


def _ler_horario(texto: str) -> datetime | None:
    """Só vale data com hora: sem horário claro, é melhor perguntar."""
    if not _COM_HORA.match(texto):
        return None
    try:
        quando = datetime.fromisoformat(texto)
    except ValueError:
        return None
    if quando.tzinfo:
        quando = quando.astimezone().replace(tzinfo=None)
    return quando.replace(second=0, microsecond=0)


def _ler_dia(texto: str) -> date | None:
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _simples(texto: str) -> str:
    """Sem acentos nem maiúsculas, para comparar o que foi dito."""
    decomposto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def _palavras(texto: str) -> set[str]:
    return set(re.findall(r"\w+", _simples(texto))) - _SEM_PESO


class Agenda:
    def __init__(self, pasta: Path, agora=datetime.now):
        self._arquivo, self._agora = Path(pasta) / "agenda.json", agora
        self._trava = threading.RLock()  # a tela, a conversa e a voz ao vivo mexem aqui
        self._itens = []
        dados = ler_json(self._arquivo, [])
        for d in dados if isinstance(dados, list) else []:
            try:
                self._itens.append(Compromisso(str(d["id"]), str(d["texto"]), datetime.fromisoformat(d["quando"]),
                                               bool(d.get("avisado"))))
            except (KeyError, TypeError, ValueError):
                pass

    def _gravar(self):
        gravar_json(self._arquivo, [{"id": c.id, "texto": c.texto, "quando": c.quando.isoformat(timespec="minutes"),
                                     "avisado": c.avisado} for c in self._itens])

    def listar(self) -> list[Compromisso]:
        with self._trava:
            return sorted(self._itens, key=lambda c: c.quando)

    def descrever(self, c: Compromisso) -> str:
        return f"{c.texto}, {por_extenso(c.quando, self._agora())}"

    def _linhas(self, itens) -> str:
        linhas = "".join(f"\n- {self.descrever(c)}" for c in itens[:_MAXIMO_NA_LISTA])
        resto = len(itens) - _MAXIMO_NA_LISTA
        return linhas + (f"\ne mais {resto}." if resto > 0 else "")

    def _pendentes(self) -> list[Compromisso]:
        hoje = self._agora().date()
        return [c for c in self.listar() if c.quando.date() >= hoje or not c.avisado]

    def marcar(self, texto: str, quando: str) -> str:
        texto = " ".join((texto or "").split()).rstrip(".")[:200]
        if not texto:
            return "O que é para eu lembrar, e em que dia e horário?"
        horario = _ler_horario(quando or "")
        if horario is None:
            return f"Para que dia e horário eu marco “{texto}”?"
        agora = self._agora()
        if horario <= agora:
            return f"Esse horário já passou ({por_extenso(horario, agora)}). Para que dia e horário eu marco?"
        with self._trava:
            for c in self._itens:
                if c.quando == horario and _simples(c.texto) == _simples(texto):
                    return f"Isso já está marcado: {self.descrever(c)}."
            novo = Compromisso(uuid.uuid4().hex, texto, horario)
            self._itens.append(novo)
            self._gravar()
        return f"Marcado: {self.descrever(novo)}."

    def consultar(self, periodo: str = "") -> str:
        hoje = self._agora().date()
        pedido = _simples(periodo)
        dia = _ler_dia(pedido)
        if pedido == "hoje":
            inicio, fim, nome = hoje, hoje, "que você tem hoje"
        elif pedido == "amanha":
            inicio = fim = hoje + timedelta(days=1)
            nome = "que você tem amanhã"
        elif pedido == "semana":
            inicio, fim, nome = hoje, hoje + timedelta(days=6 - hoje.weekday()), "que você tem nesta semana"
        elif dia:
            inicio, fim, nome = dia, dia, f"que você tem em {dia:%d/%m/%Y}"
        else:
            inicio, fim, nome = hoje, date.max, "marcados"
        itens = [c for c in self.listar() if inicio <= c.quando.date() <= fim]
        if not itens:
            return f"Você não tem compromissos {nome.removeprefix('que você tem ')}."
        return f"Compromissos {nome}:{self._linhas(itens)}"

    def desmarcar(self, termo: str, quando: str = "") -> str:
        """Só apaga quando sobra exatamente um; na dúvida, pergunta."""
        with self._trava:
            pendentes = self._pendentes()
            if not pendentes:
                return "Não achei nenhum compromisso para desmarcar."
            palavras, horario, dia = _palavras(termo), _ler_horario(quando), _ler_dia(quando)
            achados = pendentes
            if palavras:
                achados = [c for c in achados if palavras <= _palavras(c.texto)]
            if horario:
                achados = [c for c in achados if c.quando == horario]
            elif dia:
                achados = [c for c in achados if c.quando.date() == dia]
            if not achados:
                return f"Não achei esse compromisso. Os que estão marcados:{self._linhas(pendentes)}"
            sem_criterio = not (palavras or horario or dia) or bool(quando and not (horario or dia))
            if sem_criterio or len(achados) > 1:
                return f"Qual deles você quer desmarcar?{self._linhas(achados)}"
            self.apagar(achados[0].id)
        return f"Desmarcado: {self.descrever(achados[0])}."

    def apagar(self, id: str) -> None:
        with self._trava:
            self._itens = [c for c in self._itens if c.id != id]
            self._gravar()

    def vencidos(self) -> list[Compromisso]:
        """O que chegou a hora e ainda não foi avisado; cada um sai daqui uma única vez."""
        with self._trava:
            agora = self._agora()
            chegou = [c for c in self.listar() if not c.avisado and c.quando <= agora]
            for c in chegou:
                c.avisado = True
            if chegou:
                self._gravar()
        return chegou

    def lembrete(self, c: Compromisso) -> str:
        agora = self._agora()
        if agora - c.quando < timedelta(minutes=5):
            return f"Lembrete: {c.texto}."
        return f"Lembrete atrasado, era {por_extenso(c.quando, agora)}: {c.texto}."

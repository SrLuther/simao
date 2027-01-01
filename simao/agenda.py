"""Compromissos do usuário, guardados no computador (e, se ligado, também no Google Agenda)."""
import re
import threading
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from . import cancelamento
from .configuracao import gravar_json, ler_json
from .google_agenda import ErroGoogle

ACOES = ("marcar_compromisso", "listar_compromissos", "desmarcar_compromisso")
_DIAS = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")
_MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
          "outubro", "novembro", "dezembro")
_COM_HORA = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d")
_SEM_PESO = set("a o as os e de da do das dos em no na um uma com para pra meu minha "
                "compromisso lembrete agenda".split())
_MAXIMO_NA_LISTA = 15
_DIAS_DO_GOOGLE = 90  # quanto do futuro é trazido do Google Agenda
_HORA_DIA_INTEIRO = 9  # evento sem horário é lembrado de manhã
_PRAZO_CONFIRMAR = timedelta(minutes=10)


@dataclass
class Compromisso:
    id: str
    texto: str
    quando: datetime  # hora local
    avisado: bool = False
    enviado: bool = False  # existe no Google Agenda
    de_fora: bool = False  # veio do Google: não foi o Simão que criou
    ate: date | None = None  # último dia, só nos de dia inteiro
    repete: bool = False

    @property
    def ultimo_dia(self) -> date:
        return self.ate or self.quando.date()

    @property
    def hora_do_aviso(self) -> datetime:
        return self.quando.replace(hour=_HORA_DIA_INTEIRO) if self.ate else self.quando


def _data_por_extenso(dia: date, agora: datetime) -> str:
    ano = f" de {dia.year}" if dia.year != agora.year else ""
    return f"{'1º' if dia.day == 1 else dia.day} de {_MESES[dia.month - 1]}{ano}"


def por_extenso(quando: datetime, agora: datetime) -> str:
    hora, minuto = quando.hour, quando.minute
    if not minuto and hora in (0, 12):
        horario = "ao meio-dia" if hora else "à meia-noite"
    else:
        horario = f"{'à' if hora < 2 else 'às'} {hora}h" + (f"{minuto:02}" if minuto else "")
    return f"{_DIAS[quando.weekday()]}, {_data_por_extenso(quando, agora)}, {horario}"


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
    def __init__(self, pasta: Path, agora=datetime.now, google=None):
        self._arquivo, self._agora = Path(pasta) / "agenda.json", agora
        self.google = google
        self.problema = ""  # o que impediu a última conversa com o Google
        self._trava = threading.RLock()  # a tela, a conversa e a voz ao vivo mexem aqui
        self._trava_rede = threading.RLock()  # uma conversa com o Google por vez, sem segurar a tela
        self._turno, self._pergunta = 0, None  # confirmação para apagar o que veio do Google
        dados = ler_json(self._arquivo, {})
        dados = dados if isinstance(dados, dict) else {}
        self._apagar_no_google = [str(i) for i in dados.get("apagar_no_google", [])]
        self._itens = []
        for d in dados.get("itens", []):
            try:
                ate = date.fromisoformat(d["ate"]) if d.get("ate") else None
                self._itens.append(Compromisso(
                    str(d["id"]), str(d["texto"]), datetime.fromisoformat(d["quando"]), bool(d.get("avisado")),
                    bool(d.get("enviado")), bool(d.get("de_fora")), ate, bool(d.get("repete"))))
            except (KeyError, TypeError, ValueError, AttributeError):
                pass

    def _gravar(self):
        itens = [{"id": c.id, "texto": c.texto, "quando": c.quando.isoformat(timespec="minutes"),
                  "avisado": c.avisado, "enviado": c.enviado, "de_fora": c.de_fora,
                  "ate": c.ate.isoformat() if c.ate else None, "repete": c.repete} for c in self._itens]
        gravar_json(self._arquivo, {"itens": itens, "apagar_no_google": self._apagar_no_google})

    @property
    def google_ligado(self) -> bool:
        return bool(self.google and self.google.conectado)

    def nova_fala(self):
        """A pessoa falou de novo; só então uma confirmação pode valer."""
        self._turno += 1

    def sincronizar(self) -> str:
        """Manda o que falta e traz o que mudou. Devolve o problema, ou vazio."""
        if not self.google_ligado:
            self.problema = ""
            return ""
        with self._trava_rede:
            try:
                self._puxar(self._empurrar())
                self.problema = ""
            except ErroGoogle as erro:
                self.problema = str(erro)
        return self.problema

    def _empurrar(self) -> set[str]:
        for id in list(self._apagar_no_google):
            self.google.apagar(id)
            with self._trava:
                self._apagar_no_google.remove(id)
                self._gravar()
        recentes, novos = self._agora().date() - timedelta(days=7), set()
        for c in self.listar():
            if not (c.enviado or c.de_fora) and c.quando.date() >= recentes:
                self.google.criar(c.id, c.texto, c.quando)
                with self._trava:
                    c.enviado = True
                    self._gravar()
                novos.add(c.id)
        return novos

    def _puxar(self, novos: set[str]):
        agora = self._agora()
        inicio = datetime.combine(agora.date(), datetime.min.time())
        fim = inicio + timedelta(days=_DIAS_DO_GOOGLE + 1)
        with self._trava:
            # o que acabou de ser enviado pode demorar a aparecer: não é sinal de que foi apagado
            antes = {c.id for c in self._itens if c.enviado} - novos
        eventos = self.google.listar(inicio, fim)
        with self._trava:
            por_id = {c.id: c for c in self._itens}
            vistos = set()
            for e in eventos:
                if e.id in self._apagar_no_google:
                    continue
                vistos.add(e.id)
                c = por_id.get(e.id)
                mudou = c is None or c.quando != e.quando
                if c is None:
                    c = por_id[e.id] = Compromisso(e.id, e.texto, e.quando, de_fora=not e.do_simao)
                    self._itens.append(c)
                c.texto, c.quando, c.ate, c.repete, c.enviado = e.texto, e.quando, e.ate, e.repete, True
                if mudou:  # o que já tinha passado quando chegou não vira alarme
                    c.avisado = c.hora_do_aviso < agora - timedelta(minutes=5)
            sumiu = {c.id for c in self._itens if c.id in antes and c.id not in vistos
                     and c.ultimo_dia >= inicio.date() and c.quando < fim}
            self._itens = [c for c in self._itens if c.id not in sumiu
                           and not (c.de_fora and c.avisado and c.ultimo_dia < inicio.date())]
            self._gravar()

    def conectar(self, cliente: str, segredo: str, parar=None):
        self.google.conectar(cliente, segredo, parar)
        with self._trava_rede, self._trava:
            self._esquecer_google()
        self.sincronizar()

    def desconectar(self) -> bool:
        with self._trava_rede:
            revogou = self.google.desconectar()
            with self._trava:
                self._esquecer_google()
        self.problema = ""
        return revogou

    def _esquecer_google(self):
        """Outra conta pode vir depois: saem os de fora, e os do Simão serão mandados de novo."""
        self._itens = [c for c in self._itens if not c.de_fora]
        for c in self._itens:
            c.enviado = False
        self._apagar_no_google = []
        self._gravar()

    def listar(self) -> list[Compromisso]:
        with self._trava:
            return sorted(self._itens, key=lambda c: c.quando)

    def descrever(self, c: Compromisso) -> str:
        agora = self._agora()
        if not c.ate:
            return f"{c.texto}, {por_extenso(c.quando, agora)}"
        fim = f", até {_data_por_extenso(c.ate, agora)}" if c.ate > c.quando.date() else ""
        dia = f"{_DIAS[c.quando.weekday()]}, {_data_por_extenso(c.quando, agora)}"
        return f"{c.texto}, {dia}, o dia inteiro{fim}"

    def _linhas(self, itens) -> str:
        linhas = "".join(f"\n- {self.descrever(c)}" for c in itens[:_MAXIMO_NA_LISTA])
        resto = len(itens) - _MAXIMO_NA_LISTA
        return linhas + (f"\ne mais {resto}." if resto > 0 else "")

    def _pendentes(self) -> list[Compromisso]:
        hoje = self._agora().date()
        return [c for c in self.listar() if c.ultimo_dia >= hoje or not c.avisado]

    def executar(self, acao: str, dados: dict) -> tuple[str, bool]:
        """As três funções, para a conversa escrita e a ao vivo. O segundo valor diz se a
        resposta leva texto vindo do Google, que é informação e nunca ordem."""
        termo, quando, periodo = (str(dados.get(k) or "").strip() for k in ("termo", "quando", "periodo"))
        antes = {c.texto for c in self.listar() if c.de_fora}
        if acao == "marcar_compromisso":
            texto = self.marcar(termo, quando)
        elif acao == "desmarcar_compromisso":
            texto = self.desmarcar(termo, quando, str(dados.get("confirmado")).lower() in ("true", "sim"))
        else:
            texto = self.consultar(periodo)
        antes |= {c.texto for c in self.listar() if c.de_fora}
        return texto, any(t in texto for t in antes)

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
            cancelamento.conferir()
            novo = Compromisso(uuid.uuid4().hex, texto, horario)
            self._itens.append(novo)
            try:
                self._gravar()
            except OSError:
                self._itens.remove(novo)  # o que não foi para o disco não está marcado
                raise
        if self.sincronizar():
            return (f"Marcado: {self.descrever(novo)}. Por enquanto só no computador: {self.problema} "
                    "Envio ao Google quando der.")
        return f"Marcado: {self.descrever(novo)}."

    def consultar(self, periodo: str = "") -> str:
        problema = self.sincronizar()
        aviso = f"\n{problema} Mostrei o que está guardado no computador." if problema else ""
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
        itens = [c for c in self.listar() if c.quando.date() <= fim and c.ultimo_dia >= inicio]
        if not itens:
            return f"Você não tem compromissos {nome.removeprefix('que você tem ')}.{aviso}"
        return f"Compromissos {nome}:{self._linhas(itens)}{aviso}"

    def desmarcar(self, termo: str, quando: str = "", confirmado: bool = False) -> str:
        """Só apaga quando sobra exatamente um; na dúvida, pergunta."""
        self.sincronizar()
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
                achados = [c for c in achados if c.quando.date() <= dia <= c.ultimo_dia]
            if not achados:
                return f"Não achei esse compromisso. Os que estão marcados:{self._linhas(pendentes)}"
            sem_criterio = not (palavras or horario or dia) or bool(quando and not (horario or dia))
            if sem_criterio or len(achados) > 1:
                return f"Qual deles você quer desmarcar?{self._linhas(achados)}"
            alvo = achados[0]
            if alvo.de_fora and not self._confirmado(alvo, confirmado):
                so_esta = " Ele se repete: apago só esta data." if alvo.repete else ""
                return (f"Esse veio do Google Agenda, não fui eu que criei: {self.descrever(alvo)}.{so_esta} "
                        "Quer mesmo apagar lá?")
            cancelamento.conferir()
            self.apagar(alvo.id)
        if self.sincronizar():
            return (f"Desmarcado aqui: {self.descrever(alvo)}. No Google apago quando der: {self.problema}")
        return f"Desmarcado: {self.descrever(alvo)}."

    def _confirmado(self, alvo: Compromisso, confirmado: bool) -> bool:
        """Não basta o modelo dizer que sim: tem de ter perguntado, e a pessoa falado depois."""
        agora = self._agora()
        if confirmado and self._pergunta:
            id, turno, hora = self._pergunta
            if id == alvo.id and self._turno > turno and agora - hora <= _PRAZO_CONFIRMAR:
                self._pergunta = None
                return True
        self._pergunta = (alvo.id, self._turno, agora)
        return False

    def apagar(self, id: str) -> None:
        """Sai daqui na hora; do Google, na próxima sincronização."""
        with self._trava:
            antes = self._itens, list(self._apagar_no_google)
            if self.google_ligado and id not in self._apagar_no_google:
                self._apagar_no_google.append(id)
            self._itens = [c for c in self._itens if c.id != id]
            try:
                self._gravar()
            except OSError:
                self._itens, self._apagar_no_google = antes  # continua marcado
                raise

    def vencidos(self) -> list[Compromisso]:
        """O que chegou a hora e ainda não foi avisado; cada um sai daqui uma única vez."""
        with self._trava:
            agora = self._agora()
            chegou = [c for c in self.listar() if not c.avisado and c.hora_do_aviso <= agora]
            for c in chegou:
                c.avisado = True
            if chegou:
                self._gravar()
        return chegou

    def lembrete(self, c: Compromisso) -> str:
        agora = self._agora()
        if c.ate and c.quando.date() <= agora.date() <= c.ultimo_dia:
            return f"Lembrete do dia: {c.texto}."
        if agora - c.hora_do_aviso < timedelta(minutes=5):
            return f"Lembrete: {c.texto}."
        return f"Lembrete atrasado, era {por_extenso(c.quando, agora)}: {c.texto}."

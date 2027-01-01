"""A única fonte do estado visual. Recebe fatos do programa e diz qual deles aparece.

Fato persistente (ouvindo, falando...) é relido do programa a cada atualização, então não fica preso.
Evento (concluído, falha, troca) tem duração e passa sozinho.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Aparencia:
    rotulo: str
    cor: str
    brilho: float  # 0 a 1, antes da intensidade escolhida pelo dono
    pulso: float = 0.0  # ciclos por segundo; 0 é fixo
    audio: bool = False  # o brilho segue o volume


ESTADOS = {
    "repouso": Aparencia("Em repouso", "#59616B", 0.30),
    "inicializando": Aparencia("Iniciando", "#E6EDF5", 0.85),
    "ouvindo": Aparencia("Ouvindo você", "#00D9EF", 0.85, pulso=0.6, audio=True),
    "processando": Aparencia("Pensando", "#8B5CF6", 0.80),
    "raciocinando": Aparencia("Raciocinando", "#6D28D9", 0.90, pulso=0.3),
    "falando": Aparencia("Falando", "#00B7FF", 0.55, audio=True),
    "executando": Aparencia("Executando", "#22C55E", 0.80, pulso=0.5),
    "autorizacao": Aparencia("Aguardando sua autorização", "#F59E0B", 0.95, pulso=0.35),
    "concluido": Aparencia("Concluído", "#86EFAC", 0.70),
    "trocando": Aparencia("Trocando de provedor", "#3B82F6", 0.85),
    "falha": Aparencia("Algo falhou", "#EF4444", 0.85),
    "sem_conexao": Aparencia("Sem conexão", "#64748B", 0.45),
    "mudo": Aparencia("Microfone desativado", "#4B5563", 0.22),
    "desligando": Aparencia("Encerrando", "#59616B", 0.0),
}
# o primeiro vence: o que pede o dono e o que envolve o microfone não se escondem atrás de enfeite
PRIORIDADE = ("desligando", "autorizacao", "falha", "ouvindo", "falando", "executando", "raciocinando",
              "processando", "trocando", "concluido", "sem_conexao", "inicializando", "mudo", "repouso")


class Estados:
    def __init__(self):
        self._fatos: set[str] = set()
        self._eventos: dict[str, float] = {}

    def atualizar(self, fatos: dict):
        for nome in fatos:
            ESTADOS[nome]  # nome errado aparece na hora
        self._fatos = {nome for nome, vale in fatos.items() if vale}

    def evento(self, nome: str, duracao: float, agora: float):
        ESTADOS[nome]
        self._eventos[nome] = agora + duracao

    def atual(self, agora: float) -> str:
        self._eventos = {n: fim for n, fim in self._eventos.items() if fim > agora}
        ativos = self._fatos | set(self._eventos)
        return next((n for n in PRIORIDADE if n in ativos), "repouso")

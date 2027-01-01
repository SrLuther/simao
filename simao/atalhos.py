"""Atalhos e ajustes do overlay (etapa 2B.3). Sem tela: o que se grava e como se interpreta."""
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .configuracao import gravar_json, ler_json

log = logging.getLogger("simao.overlay")

ACOES = {"mostrar": "Mostrar ou ocultar o overlay", "selecionar": "Selecionar uma região da tela",
         "cliques": "Deixar os cliques passarem (liga e desliga)", "copiar": "Copiar o texto lido",
         "cancelar": "Cancelar a operação", "microfone": "Responder falando (liga e desliga)",
         "ouvir": "Ouvir a tradução", "copiar_resposta": "Copiar a resposta traduzida"}
PADRAO = {"mostrar": "Ctrl+Alt+O", "selecionar": "Ctrl+Alt+R", "cliques": "Ctrl+Alt+T",
          "copiar": "Ctrl+Alt+C", "cancelar": "Ctrl+Alt+X", "microfone": "Ctrl+Alt+M",
          "ouvir": "Ctrl+Alt+V", "copiar_resposta": "Ctrl+Alt+P"}
RESERVADOS = ("Ctrl+Alt+S",)  # o de falar com o Simão
_MODIFICADORES = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}


def interpretar(texto: str) -> tuple[int, int]:
    """"Ctrl+Alt+O" -> (modificadores, tecla) do Windows. Exige Ctrl, Alt ou Win: senão a tecla
    deixaria de funcionar no jogo."""
    partes = [p.strip().lower() for p in str(texto).split("+")]
    *marcas, tecla = partes
    if any(m not in _MODIFICADORES for m in marcas):
        raise ValueError(texto)
    modificadores = 0
    for marca in marcas:
        modificadores |= _MODIFICADORES[marca]
    if not modificadores & ~_MODIFICADORES["shift"]:
        raise ValueError(texto)
    if len(tecla) == 1 and tecla.isascii() and tecla.isalnum():
        return modificadores, ord(tecla.upper())
    if tecla[:1] == "f" and tecla[1:].isdigit() and 1 <= int(tecla[1:]) <= 12:
        return modificadores, 0x6F + int(tecla[1:])
    raise ValueError(texto)


def conflitos(teclas: dict) -> dict:
    """Ação -> por que o atalho dela não serve."""
    lidas, problemas = {}, {}
    for acao, texto in teclas.items():
        try:
            lidas[acao] = interpretar(texto)
        except ValueError:
            problemas[acao] = "atalho inválido"
    reservadas = [interpretar(t) for t in RESERVADOS]
    for acao, tecla in lidas.items():
        if tecla in reservadas:
            problemas[acao] = "já é o atalho de falar com o Simão"
        elif list(lidas.values()).count(tecla) > 1:
            problemas[acao] = "repetido em outra ação"
    return problemas


@dataclass
class Ajustes:
    opacidade: float = 0.92
    x: int | None = None
    y: int | None = None
    largura: int = 460
    altura: int = 480
    compacto: bool = False
    economia: bool = False
    idioma: str = ""  # vazio: o primeiro que o Windows souber ler
    traduzir_sozinho: bool = True
    ouvir_sozinho: bool = False
    glossario: str = ""  # uma linha por termo: "tame = domar"
    atalhos: dict = field(default_factory=lambda: dict(PADRAO))

    @classmethod
    def carregar(cls, arquivo: Path) -> "Ajustes":
        dados = ler_json(Path(arquivo), {})
        a = cls()
        if not isinstance(dados, dict):
            return a
        for nome, tipo in (("opacidade", (int, float)), ("x", int), ("y", int), ("largura", int),
                           ("altura", int), ("compacto", bool), ("economia", bool), ("idioma", str),
                           ("traduzir_sozinho", bool), ("ouvir_sozinho", bool), ("glossario", str)):
            if isinstance(dados.get(nome), tipo):
                setattr(a, nome, dados[nome])
        a.opacidade = min(1.0, max(0.3, a.opacidade))
        teclas = dados.get("atalhos")
        if isinstance(teclas, dict):
            a.atalhos |= {k: v for k, v in teclas.items() if k in ACOES and isinstance(v, str)}
        return a

    def salvar(self, arquivo: Path):
        try:
            gravar_json(Path(arquivo), asdict(self))
        except OSError as erro:
            log.error("ajustes do overlay não gravados: %s", type(erro).__name__)

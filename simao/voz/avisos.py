"""Avisos gravados, que tocam mesmo sem internet. Regravar: ferramentas/gerar_avisos.py"""
import sys
import wave
import winsound
from pathlib import Path

TEXTOS = {
    "reconectando": "Perdi a conexão. Tentando de novo.",
    "voltou": "Voltei. Pode repetir?",
    "internet": "Sem conexão. Confira a internet.",
    "cota": "Acabou o limite gratuito por agora.",
    "chave": "A chave do Gemini foi recusada.",
    "microfone": "Não consegui usar o microfone.",
    "som": "Tive um problema com o som.",
    "falha": "Não consegui manter a conversa.",
}


def caminho(nome: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parents[2]))
    return base / "assets" / "avisos" / f"{nome}.wav"


def _duracao(arquivo: Path) -> float:
    """Segundos de um aviso inteiro e no formato certo; erro se estiver estragado."""
    with wave.open(str(arquivo)) as w:
        dados = w.readframes(w.getnframes())
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (24000, 1, 2):
            raise wave.Error("formato inesperado")
        if not any(dados) or len(dados) != w.getnframes() * 2:
            raise wave.Error("vazio ou incompleto")
        return w.getnframes() / w.getframerate()


def problemas() -> list[str]:
    """Nomes dos avisos que faltam ou estão estragados."""
    ruins = []
    for nome in TEXTOS:
        try:
            _duracao(caminho(nome))
        except (OSError, EOFError, wave.Error):
            ruins.append(nome)
    return ruins


def tocar(nome: str) -> float:
    """Toca sem esperar e devolve quanto o aviso dura; zero se não tocou."""
    arquivo = caminho(nome)
    try:
        duracao = _duracao(arquivo)
        winsound.PlaySound(str(arquivo), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except (OSError, EOFError, RuntimeError, wave.Error):
        return 0.0
    return duracao

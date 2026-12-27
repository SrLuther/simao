"""Separa barulho, fala solta e pedido no que o Gemini transcreve."""
import re
import unicodedata

VOZ_MINIMA_S = 0.3
_MARCAS = re.compile(r"<[^>]*>|\[[^\]]*\]|\([^)]*\)")  # <noise>, [ruído], (tosse)
_MURMURIOS = {"é", "e", "h", "hm", "hmm", "hum", "humm", "hã", "ah", "ahn", "ãh", "eh", "éh", "uh", "uhum",
              "aham", "mm", "mmm", "oh", "ih", "ué", "tsc", "psiu", "shh"}
_ORDENS = {"sim", "não", "nao", "para", "pare", "parar", "continua", "continue", "repete", "repita",
           "notícias", "noticias", "cancela", "cancele", "ajuda", "volta", "tchau"}


def _latina(palavra: str) -> bool:
    return all(not c.isalpha() or unicodedata.name(c, "").startswith("LATIN") for c in palavra)


def classificar(texto: str, voz_s: float | None = None) -> str:
    """"nada" (barulho), "fraca" (uma palavra solta, ou curta e sem som no microfone) ou "pedido".

    voz_s: segundos de som no nível de fala desde a última resposta; None quando não se sabe.
    """
    palavras = [p for p in re.findall(r"\w+", _MARCAS.sub(" ", texto).casefold())
                if _latina(p) and p not in _MURMURIOS]
    if not palavras:
        return "nada"
    if any(p in _ORDENS or p.isdigit() for p in palavras) and len(palavras) <= 2:
        return "pedido"
    if len(palavras) == 1 or (len(palavras) == 2 and voz_s is not None and voz_s < VOZ_MINIMA_S):
        return "fraca"
    return "pedido"

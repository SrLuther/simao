"""Palavras do usuário e, se ele escolher, transcrição pelo Google."""
import base64
import io
import re
import wave

import numpy as np
import requests

URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent"
PEDIDO = ("Transcreva exatamente o que é dito, em português do Brasil. Responda só com a transcrição; "
          "se não houver fala, responda vazio. Palavras que podem aparecer: {}.")
LIMITE = 40  # lista longa demais faz o reconhecedor inventar


def palavras(config, cidade: str = "") -> list[str]:
    todas = ["Simão", config.nome_usuario, config.cidade or cidade,
             *re.split(r"[,;\n]", config.vocabulario)]
    vistas, saida = set(), []
    for p in (x.strip() for x in todas):
        if p and p.casefold() not in vistas:
            vistas.add(p.casefold())
            saida.append(p)
    return saida[:LIMITE]


def _wav(audio: np.ndarray) -> bytes:
    saida = io.BytesIO()
    with wave.open(saida, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    return saida.getvalue()


class TranscritorGoogle:
    """Usa o Google só se escolhido nas configurações; se falhar, transcreve no computador."""

    def __init__(self, config, local, lista, postar=requests.post):
        self.config, self.local, self.lista, self._postar = config, local, lista, postar

    def __call__(self, audio: np.ndarray) -> str:
        chave = self.config.chave_gemini.strip()
        if self.config.transcritor != "google" or not chave:
            return self.local(audio)
        corpo = {"contents": [{"parts": [
            {"text": PEDIDO.format(", ".join(self.lista()))},
            {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(_wav(audio)).decode()}}]}]}
        try:
            r = self._postar(URL, headers={"x-goog-api-key": chave}, json=corpo, timeout=20)
            if r.status_code != 200:
                return self.local(audio)
            partes = r.json()["candidates"][0]["content"].get("parts", [])
            return "".join(p.get("text", "") for p in partes).strip()
        except (requests.RequestException, ValueError, KeyError, IndexError):
            return self.local(audio)

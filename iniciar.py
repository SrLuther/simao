"""Ponto de entrada do executável."""
import os
import sys

if sys.stdout is None:  # .exe sem console
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

if "--autoteste" in sys.argv:  # confere se o .exe leva as bibliotecas
    import ctranslate2, faster_whisper, sounddevice
    from google import genai
    from google.genai import types
    genai.Client(api_key="x", http_options={"api_version": "v1beta"}).aio.live
    from simao import cancelamento, chaves, instancia, registro  # noqa: F401
    from simao.voz import acoes, avisos, ruido  # noqa: F401
    from simao.visual.pantera import REFERENCIA  # o rosto viaja dentro do programa
    import pypdf  # noqa: F401 - os anexos em PDF
    sys.exit(1 if avisos.problemas() or not REFERENCIA.is_file() else 0)

from simao.__main__ import main

main()

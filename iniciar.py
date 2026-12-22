"""Ponto de entrada do executável."""
import os
import sys

if sys.stdout is None:  # .exe sem console
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

from simao.__main__ import main

main()

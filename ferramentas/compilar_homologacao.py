"""Compila a versão de homologação em build/homologacao, sem tocar em dist/ (a versão em uso).

Ela usa dados separados (%APPDATA%\\Simao-homologacao) e não muda o início automático do Windows.
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).parents[1]
SAIDA = RAIZ / "build" / "homologacao"
PASTA = SAIDA / "dist" / "Simao"

subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN",
                "--distpath", str(SAIDA / "dist"), "--workpath", str(SAIDA / "work"), str(RAIZ / "simao.spec")],
               cwd=RAIZ, check=True)
(PASTA / "HOMOLOGACAO").write_text("Versão em teste. Sem este arquivo ela passa a se comportar como a normal.\n",
                                   encoding="utf-8")
subprocess.run([str(PASTA / "Simao.exe"), "--autoteste"], check=True)
print(f"Pronto, autoteste aprovado: {PASTA / 'Simao.exe'}")

import re
import tomllib
from pathlib import Path

from PySide6.QtWidgets import QLabel

import simao
from simao.configuracao import Config
from simao.memoria import Memoria
from simao.ui.configuracoes import DialogoConfiguracoes

RAIZ = Path(__file__).parents[1]


def test_pyproject_tem_a_mesma_versao():
    dados = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    assert dados["project"]["version"] == simao.__version__


def test_changelog_comeca_pela_versao_atual():
    texto = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## \[(\d+\.\d+\.\d+)\]", texto, re.MULTILINE).group(1) == simao.__version__


def test_configuracoes_mostram_a_versao(app, tmp_path):
    dialogo = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=lambda c: None)
    assert any(f"versão {simao.__version__}" in r.text() for r in dialogo.findChildren(QLabel))

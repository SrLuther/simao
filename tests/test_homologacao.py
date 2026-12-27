"""A versão de homologação não mexe no que a versão em uso usa."""
import json

from PySide6.QtWidgets import QLabel

from simao import configuracao
from simao.configuracao import Config
from simao.memoria import Memoria


def preparar(tmp_path, monkeypatch, homologacao=True):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    if homologacao:
        monkeypatch.setenv("SIMAO_HOMOLOGACAO", "1")
    else:
        monkeypatch.delenv("SIMAO_HOMOLOGACAO", raising=False)
    original = tmp_path / "Simao"
    original.mkdir()
    dados = {"chave_gemini": "g", "iniciar_com_windows": True, "atalho_criado": False, "nome_usuario": "Ana"}
    (original / "config.json").write_text(json.dumps(dados), encoding="utf-8")
    (original / "memoria.json").write_text("[]", encoding="utf-8")
    return original


def test_dados_separados_com_copia_so_das_configuracoes(tmp_path, monkeypatch):
    original = preparar(tmp_path, monkeypatch)
    antes = (original / "config.json").read_bytes()
    configuracao.preparar_homologacao()
    pasta = configuracao.pasta_dados()
    assert pasta == tmp_path / "Simao-homologacao" and [p.name for p in pasta.iterdir()] == ["config.json"]
    c = configuracao.carregar()
    assert (c.chave_gemini, c.nome_usuario, c.iniciar_com_windows, c.atalho_criado) == ("g", "Ana", False, True)
    c.nome_usuario = "Outra"
    configuracao.salvar(c)
    configuracao.preparar_homologacao()  # abrir de novo não recopia por cima
    assert configuracao.carregar().nome_usuario == "Outra" and (original / "config.json").read_bytes() == antes


def test_versao_normal_continua_na_pasta_de_sempre(tmp_path, monkeypatch):
    original = preparar(tmp_path, monkeypatch, homologacao=False)
    configuracao.preparar_homologacao()
    assert configuracao.pasta_dados() == original and not (tmp_path / "Simao-homologacao").exists()


def test_modelos_de_voz_sao_os_mesmos(tmp_path, monkeypatch):
    preparar(tmp_path, monkeypatch)
    assert configuracao.pasta_modelos() == tmp_path / "Simao" / "modelos"


def test_marca_ao_lado_do_exe(tmp_path, monkeypatch):
    monkeypatch.delenv("SIMAO_HOMOLOGACAO", raising=False)
    monkeypatch.setattr(configuracao.sys, "frozen", True, raising=False)
    monkeypatch.setattr(configuracao.sys, "executable", str(tmp_path / "Simao.exe"))
    assert not configuracao.homologacao()
    (tmp_path / "HOMOLOGACAO").write_text("")
    assert configuracao.homologacao()


def test_homologacao_nao_mexe_no_windows(monkeypatch):
    from simao.__main__ import mexe_no_windows

    monkeypatch.setattr(configuracao.sys, "frozen", True, raising=False)
    monkeypatch.setenv("SIMAO_HOMOLOGACAO", "1")
    assert not mexe_no_windows()
    monkeypatch.delenv("SIMAO_HOMOLOGACAO")
    assert mexe_no_windows()


def test_configuracoes_desligam_o_inicio_automatico_na_homologacao(app, tmp_path, monkeypatch):
    from simao.ui.configuracoes import DialogoConfiguracoes

    monkeypatch.setenv("SIMAO_HOMOLOGACAO", "1")
    d = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=lambda c: None)
    assert not d.iniciar.isEnabled() and any("homologação" in r.text() for r in d.findChildren(QLabel))

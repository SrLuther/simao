import hashlib

import pytest

from simao import arquivos
from tests.test_conversa import IA, nova

SETUP = b"instalador de mentira"
URL = "https://github.com/gelenmedya/rustyfiles/releases/download/v9/rustyfiles-win-Setup.exe"


def release(url=URL, digest="sha256:" + hashlib.sha256(SETUP).hexdigest()):
    return {"tag_name": "v9", "assets": [{"name": "rustyfiles-win-Setup.exe",
                                          "browser_download_url": url, "digest": digest}]}


def test_localiza_quando_instalado(tmp_path):
    assert arquivos.localizar({"LOCALAPPDATA": str(tmp_path)}) is None
    exe = tmp_path / "rustyfiles" / "current" / "rustyfiles.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    assert arquivos.localizar({"LOCALAPPDATA": str(tmp_path)}) == exe


def test_baixa_confere_e_marca_como_vindo_da_internet(tmp_path):
    caminho = arquivos.baixar_instalador(tmp_path, consultar=lambda: release(), baixar=lambda u: SETUP)
    assert caminho.read_bytes() == SETUP
    assert "ZoneId=3" in open(f"{caminho}:Zone.Identifier").read()


@pytest.mark.parametrize("dados", [release(digest="sha256:" + "0" * 64), release(digest=None),
                                   release(url="https://exemplo.com/rustyfiles-win-Setup.exe"),
                                   {"assets": []}])
def test_recusa_o_que_nao_confere(tmp_path, dados):
    with pytest.raises(arquivos.ErroArquivos):
        arquivos.baixar_instalador(tmp_path, consultar=lambda: dados, baixar=lambda u: SETUP)
    assert not list(tmp_path.glob("*.exe"))


def test_so_abre_pastas_que_existem(tmp_path):
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "virus.exe").write_bytes(b"")
    assert arquivos.pasta_de("minha pasta de Downloads", casa=tmp_path) == tmp_path / "Downloads"
    assert arquivos.pasta_de(str(tmp_path), casa=tmp_path) == tmp_path
    for ruim in (str(tmp_path / "virus.exe"), "nada disso", r"\\servidor\pasta", "--shell-restart"):
        assert arquivos.pasta_de(ruim, casa=tmp_path) is None


def test_abre_no_rustyfiles_ou_no_explorador(tmp_path):
    chamados = []
    arquivos.abrir(tmp_path, exe="rf.exe", executar=chamados.append, explorador=chamados.append)
    arquivos.abrir(tmp_path, exe=None, executar=chamados.append, explorador=chamados.append)
    assert chamados == [["rf.exe", str(tmp_path)], str(tmp_path)]


def test_pedir_para_abrir_uma_pasta(tmp_path):
    ia = IA({"acao": "abrir_pasta", "termo": "downloads"})
    c, *_ = nova(tmp_path, ia)
    pedidos = []
    c.abrir_pasta = lambda nome: pedidos.append(nome) or "Abri a pasta Downloads."
    assert c.responder("abra meus downloads").texto == "Abri a pasta Downloads."
    assert pedidos == ["downloads"]

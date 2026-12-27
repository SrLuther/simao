import logging
import threading

import pytest

from simao import registro


@pytest.fixture
def log(tmp_path):
    registro.iniciar(tmp_path)
    yield lambda: (tmp_path / "simao.log").read_text(encoding="utf-8")
    registro.encerrar()


@pytest.mark.parametrize("segredo", [
    "AIzaSyA1234567890abcdefghijklmnopqrstu",
    "nvapi-abcdefghijklmnopqrstuvwxyz012345",
    "ya29.a0AfH6SMBxxxxxxxxxxxxxxxxxxxxxxxx",
    "GOCSPX-abcdefghijklmnop",
    "fulano@exemplo.com",
])
def test_formatos_de_segredo_sao_apagados(log, segredo):
    logging.getLogger("simao.teste").warning("falhou com %s no fim", segredo)
    assert segredo not in log() and "no fim" in log()


def test_cabecalho_e_endereco_com_chave(log):
    logging.getLogger("simao.teste").warning("Authorization: Bearer abc.def-123 url ?key=xyz987&a=1")
    assert "abc.def-123" not in log() and "xyz987" not in log() and "a=1" in log()


def test_chave_configurada_de_qualquer_formato(log):
    registro.esconder("minha-chave-estranha-42", "", "ab")
    logging.getLogger("simao.teste").warning("erro: minha-chave-estranha-42 cabe")
    assert "estranha" not in log() and "cabe" in log()  # "ab" curto demais para esconder


def test_rastro_de_excecao_tambem_e_limpo(log):
    try:
        raise RuntimeError("chave AIzaSyA1234567890abcdefghijklmnopqrstu recusada")
    except RuntimeError:
        logging.getLogger("simao.teste").exception("deu ruim")
    assert "AIzaSy" not in log() and "RuntimeError" in log()


def test_erro_solto_em_thread_vai_para_o_log(log):
    def quebra():
        raise ValueError("solto")

    t = threading.Thread(target=quebra)
    t.start()
    t.join()
    assert "solto" in log()


def test_o_log_gira(tmp_path):
    registro.iniciar(tmp_path, maximo=2000, copias=2)
    for i in range(300):
        logging.getLogger("simao.teste").warning("linha %d %s", i, "x" * 40)
    registro.encerrar()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["simao.log", "simao.log.1", "simao.log.2"]


def test_pasta_sem_permissao_nao_impede_de_abrir(tmp_path):
    arquivo = tmp_path / "arquivo"
    arquivo.write_text("")
    registro.iniciar(arquivo)  # não é pasta
    registro.encerrar()

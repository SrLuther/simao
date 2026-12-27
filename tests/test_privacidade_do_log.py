"""O log não pode ter chaves, dados pessoais nem o que foi conversado."""
import logging
import threading
import time
from types import SimpleNamespace as NS

import pytest

from simao import registro
from simao.configuracao import Config
from simao.voz import vivo
from tests.test_conversa import IA, nova

CONVERSA = "o resultado do exame deu positivo"


@pytest.fixture
def log(tmp_path):
    pasta = tmp_path / "log"
    pasta.mkdir()
    registro.iniciar(pasta)
    yield lambda: "".join(p.read_text(encoding="utf-8") for p in pasta.iterdir())
    registro.encerrar()


def anotar(texto, *args):
    logging.getLogger("simao.teste").warning(texto, *args)


@pytest.mark.parametrize("texto,segredo", [
    ('{"client_secret": "abc123def456"}', "abc123def456"),
    ("{'refresh_token': 'zzz999zzz999'}", "zzz999zzz999"),
    ('"access_token":"qwerty123456"', "qwerty123456"),
    ("api_key=sk_outro_formato_123", "sk_outro_formato_123"),
    ("password: hunter2hunter", "hunter2hunter"),
    ("senha=minhasenha1", "minhasenha1"),
    ("Authorization: Basic dXNlcjpwYXNzd29yZA==", "dXNlcjpwYXNzd29yZA"),
    ("cpf 123.456.789-09", "123.456.789-09"),
    ("ligue (81) 99876-5432 hoje", "99876-5432"),
    ("https://meu-pc.tail1234.ts.net/x", "meu-pc.tail1234"),
    (r"C:\Users\Fulana\Documents\a.txt", "Fulana"),
    ("C:/Users/Beltrano/x", "Beltrano"),
])
def test_dado_sensivel(log, texto, segredo):
    anotar("erro: %s fim", texto)
    assert segredo not in log() and "fim" in log()


def test_mensagem_de_excecao_nunca_vai_para_o_log(log):
    try:
        try:
            {}[CONVERSA]
        except KeyError as e:
            raise ValueError(CONVERSA) from e
    except ValueError:
        logging.getLogger("simao.teste").exception("deu ruim")
    assert CONVERSA not in log() and "ValueError" in log() and "KeyError" in log() and "test_priv" in log()


def test_erro_solto_nao_leva_a_mensagem(log):
    def quebra():
        raise RuntimeError(CONVERSA)

    t = threading.Thread(target=quebra)
    t.start()
    t.join()
    assert CONVERSA not in log() and "RuntimeError" in log()


def test_resumo_de_erro_so_tem_tipo_e_codigo():
    class Api(Exception):
        code = 1007

    assert registro.resumo(Api(CONVERSA)) == "Api codigo=1007"


def test_acao_ao_vivo_que_falha_nao_registra_o_conteudo(log, tmp_path):
    def falha(*a):
        raise ValueError(CONVERSA)

    f = vivo.Ferramentas(NS(agenda=NS(executar=falha), fontes=None))
    f.executar("marcar_compromisso", {"termo": CONVERSA})
    f.executar(CONVERSA, {})
    assert CONVERSA not in log() and "ValueError" in log()


def test_conversa_por_texto_que_falha_nao_registra_o_conteudo(log, tmp_path):
    c, *_ = nova(tmp_path, IA())
    c.ia.perguntar = lambda *a, **k: (_ for _ in ()).throw(TypeError(CONVERSA))
    c.responder(CONVERSA)
    assert CONVERSA not in log() and "TypeError" in log()


def test_queda_da_conversa_nao_registra_o_que_o_erro_trouxe(log, app, monkeypatch):
    from tests.test_robustez_vivo import Cliente, montar

    monkeypatch.setattr(vivo, "ESPERAS_S", (0.01,))
    monkeypatch.setattr(vivo, "MAX_FALHAS", 2)
    viva, rodar, visto = montar(Cliente(*[RuntimeError(CONVERSA)] * 3))
    rodar()
    assert CONVERSA not in log() and "caiu" in log()


def test_registro_gigante_e_cortado_e_o_total_tem_limite(tmp_path):
    registro.iniciar(tmp_path, maximo=20_000, copias=3)
    for _ in range(100):
        anotar("x" * 50_000)
    registro.encerrar()
    arquivos = list(tmp_path.iterdir())
    assert len(arquivos) <= 4 and all(p.stat().st_size <= 20_000 for p in arquivos)


@pytest.mark.parametrize("bloco", ["x", "a.", "a-", "a@", "1.", "9"])
def test_texto_enorme_nao_congela(bloco):
    inicio = time.monotonic()
    registro.limpar(bloco * (8000 // len(bloco)))
    assert time.monotonic() - inicio < 0.5


def test_log_aberto_por_outro_programa_nao_derruba(tmp_path):
    registro.iniciar(tmp_path, maximo=500, copias=1)
    anotar("antes")
    with open(tmp_path / "simao.log", encoding="utf-8"):
        for i in range(50):
            anotar("durante %d %s", i, "y" * 100)
    anotar("depois")
    registro.encerrar()
    assert "depois" in (tmp_path / "simao.log").read_text(encoding="utf-8")


def test_config_de_teste_nao_e_gravada_pelo_botao_testar(app, tmp_path):
    from simao.memoria import Memoria
    from simao.ui.configuracoes import DialogoConfiguracoes

    gravou = []
    d = DialogoConfiguracoes(Config(), Memoria(tmp_path), gravar=gravou.append, testar=lambda *a: (True, "ok"))
    d.gemini.setText("chave-colada-123")
    d.testar_gemini.click()
    assert gravou == [] and "chave-colada" not in registro.limpar("chave-colada-123")

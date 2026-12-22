import pytest
import requests

from simao.configuracao import Config
from simao.ia import ClienteIA, ErroIA


class Falsa:
    def __init__(self, status, texto="oi"):
        self.status_code = status
        self._texto = texto

    def json(self):
        return {"choices": [{"message": {"content": self._texto}}]}


def postar_de(mapa, chamadas):
    def postar(url, headers, json, timeout):
        chamadas.append((url, json))
        r = mapa["gemini" if "google" in url else "nvidia"]
        if isinstance(r, Exception):
            raise r
        return r

    return postar


DUAS = dict(chave_nvidia="nv-segredo", chave_gemini="gm-segredo")
MSG = [{"role": "user", "content": "oi"}]


def test_usa_o_preferido():
    chamadas = []
    c = ClienteIA(Config(provedor_preferido="gemini", **DUAS),
                  postar_de({"gemini": Falsa(200), "nvidia": Falsa(200)}, chamadas))
    assert c.perguntar(MSG).provedor == "gemini"
    assert len(chamadas) == 1


@pytest.mark.parametrize("falha", [Falsa(429), Falsa(503), Falsa(401), requests.Timeout()])
def test_falha_passa_para_o_outro(falha):
    chamadas = []
    c = ClienteIA(Config(**DUAS), postar_de({"nvidia": falha, "gemini": Falsa(200)}, chamadas))
    assert c.perguntar(MSG).provedor == "gemini"
    assert len(chamadas) == 2


def test_os_dois_falham():
    chamadas = []
    c = ClienteIA(Config(**DUAS), postar_de({"nvidia": Falsa(429), "gemini": Falsa(500)}, chamadas))
    with pytest.raises(ErroIA):
        c.perguntar(MSG)
    assert len(chamadas) == 2


def test_sem_chave():
    chamadas = []
    c = ClienteIA(Config(), postar_de({}, chamadas))
    with pytest.raises(ErroIA, match="configurações"):
        c.perguntar(MSG)
    assert chamadas == []


def test_erro_nao_expoe_chave():
    c = ClienteIA(Config(**DUAS), postar_de(
        {"nvidia": requests.ConnectionError("nv-segredo"), "gemini": Falsa(401)}, []))
    with pytest.raises(ErroIA) as e:
        c.perguntar(MSG)
    assert "segredo" not in str(e.value)


def test_imagem_usa_modelo_de_visao():
    chamadas = []
    cfg = Config(chave_nvidia="x", modelos={"nvidia": {"texto": "t", "visao": "v"}})
    ClienteIA(cfg, postar_de({"nvidia": Falsa(200)}, chamadas)).perguntar(MSG, imagem_png=b"png")
    corpo = chamadas[0][1]
    assert corpo["model"] == "v"
    assert corpo["messages"][-1]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_remove_raciocinio_do_modelo():
    c = ClienteIA(Config(chave_nvidia="x"),
                  postar_de({"nvidia": Falsa(200, "<think>hmm</think>\nOlá!")}, []))
    assert c.perguntar(MSG).texto == "Olá!"

from simao.configuracao import Config
from simao.ia import PROVEDORES, ClienteIA, ErroIA
from tests.test_conversa import IA, nova


class R:
    status_code = 200

    def json(self):
        return {"choices": [{"message": {"content": "ok"}}]}


def test_cada_papel_usa_o_seu_modelo():
    usados = []
    c = ClienteIA(Config(chave_nvidia="a"), lambda url, **k: usados.append((k["json"]["model"], k["timeout"])) or R())
    c.perguntar([{"role": "user", "content": "x"}])
    c.perguntar([{"role": "user", "content": "x"}], pensar=True)
    assert usados[0][0] == PROVEDORES["nvidia"]["texto"] != usados[1][0] == PROVEDORES["nvidia"]["pensador"]
    assert usados[1][1] > usados[0][1]


class IAcomPapeis(IA):
    def perguntar(self, mensagens, imagem_png=None, pensar=False):
        self.papeis = [*getattr(self, "papeis", []), pensar]
        return super().perguntar(mensagens, imagem_png)


def test_pergunta_pesada_avisa_e_passa_para_o_pensador(tmp_path):
    ia = IAcomPapeis({"acao": "pensar"}, "Dá 1269 reais.")
    c, *_ = nova(tmp_path, ia)
    avisos = []
    c.avisar = avisos.append
    assert c.responder("juros de 1000 a 1% por 2 anos?").texto == "Dá 1269 reais."
    assert ia.papeis == [False, True] and len(avisos) == 1


def test_pensador_fora_usa_o_rapido(tmp_path):
    ia = IAcomPapeis({"acao": "pensar"}, ErroIA("fora"), "Resposta simples")
    c, *_ = nova(tmp_path, ia)
    assert c.responder("pergunta difícil").texto == "Resposta simples"
    assert ia.papeis == [False, True, False]

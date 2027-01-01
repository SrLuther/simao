"""O contrato da etapa 1, gravado antes do núcleo de ferramentas: nada disso pode mudar sem querer."""
import json
from pathlib import Path

import pytest

from simao import conversa
from simao.nucleo import PADRAO
from simao.voz import vivo
from tests.test_conversa import IA, Fontes, Pagina, nova

CONTRATO = json.loads((Path(__file__).parent / "dados" / "contrato_etapa1.json").read_text(encoding="utf-8"))


def test_declaracoes_da_voz_iguais():
    assert vivo.DECLARACOES == CONTRATO["declaracoes_voz"]


def test_instrucao_do_texto_igual(tmp_path):
    ia = IA({"acao": "responder", "resposta": "ok"})
    c, *_ = nova(tmp_path, ia)
    c.responder("qualquer coisa")
    sistema = ia.chamadas[0][0][0]["content"]
    antes, depois = CONTRATO["instrucao_texto"].split("Agora: {agora}.")
    assert sistema.startswith(antes.replace("{{", "{"))
    assert sistema.endswith(depois.split("{memoria}")[1].replace("{{", "{").replace("}}", "}"))


def test_prazos_iguais():
    assert vivo.PRAZOS_S == CONTRATO["prazos_s"]


class Remoto:
    def __init__(self):
        self.pedidos = []

    def pedir(self, acao):
        self.pedidos.append(acao)
        return f"remoto: {acao}"


class Agenda:
    def __init__(self):
        self.pedidos = []

    def nova_fala(self):
        pass

    def executar(self, acao, dados):
        self.pedidos.append((acao, {k: str(dados.get(k) or "") for k in ("termo", "quando", "periodo", "confirmado")}))
        return "agenda ok", True


def montar(tmp_path, *respostas, **kw):
    c, config, memoria, salvos = nova(tmp_path, IA(*respostas), **kw)
    c.remoto, c.agenda = Remoto(), Agenda()
    abertas = []
    c.abrir_pasta = lambda n: abertas.append(n) or "Abri."
    return c, abertas, salvos


@pytest.mark.parametrize("dados,pedido,esperado", [
    ({"acao": "abrir_pasta", "termo": " downloads "}, "abra", "Abri."),
    ({"acao": "abrir_pasta", "termo": "", "resposta": "Qual?"}, "abra", "Qual?"),
    ({"acao": "definir_nome", "termo": "", "resposta": "Como?"}, "me chame", "Como?"),
    ({"acao": "definir_nome", "termo": "Bia"}, "me chame de Bia", "Combinado! Vou te chamar de Bia."),
    ({"acao": "ligar_remoto"}, "ligar o acesso remoto", "remoto: ligar"),
    ({"acao": "ligar_remoto"}, "oi", 'Para isso, peça "ligar o acesso remoto".'),
    ({"acao": "desligar_remoto"}, "desliga", "remoto: desligar"),
    ({"acao": "estado_remoto"}, "como está", "remoto: estado"),
    ({"acao": "marcar_compromisso", "termo": "x", "quando": "2027-01-01T10:00"}, "marca", "agenda ok"),
    ({"acao": "inexistente", "resposta": "eco"}, "oi?", "eco"),
    ({"acao": "lembrar", "resposta": "eco"}, "oi?", "eco"),
])
def test_acoes_do_texto(tmp_path, dados, pedido, esperado):
    c, *_ = montar(tmp_path, dados)
    assert c.responder(pedido).texto == esperado


def test_agenda_do_texto_recebe_os_campos_e_marca_a_internet(tmp_path):
    c, *_ = montar(tmp_path, {"acao": "desmarcar_compromisso", "termo": "x", "confirmado": True})
    c.responder("apaga")
    assert c.agenda.pedidos == [("desmarcar_compromisso",
                                 {"termo": "x", "quando": "", "periodo": "", "confirmado": "True"})]
    assert c.historico[-1]["content"] == conversa.DA_INTERNET + "agenda ok"


@pytest.mark.parametrize("acao,pesquisa", [("google", "gatos"), ("noticias", "gatos"), ("wikipedia", "gatos")])
def test_sem_itens_cai_no_navegador(tmp_path, acao, pesquisa):
    pagina = Pagina("achado")
    c, *_ = montar(tmp_path, {"acao": acao, "termo": "gatos"}, {"resposta": "resumo"}, pagina=pagina,
                   fontes=Fontes())
    assert c.responder("sobre gatos").texto == "resumo"
    assert pagina.pesquisas == [pesquisa]


def test_ver_pagina_manda_a_imagem(tmp_path):
    c, *_ = montar(tmp_path, {"acao": "ver_pagina"}, {"resposta": "vi"})
    assert c.responder("o que é isso").texto == "vi"
    assert c.ia.chamadas[1][1] == b"png"


@pytest.mark.parametrize("nome,args,esperado", [
    ("abrir_pasta", {"nome": "  docs "}, "Abri."),
    ("abrir_pasta", None, "Abri."),
    ("desligar_acesso_remoto", {}, "remoto: desligar"),
    ("listar_compromissos", {"periodo": "hoje"}, "agenda ok"),
    ("lembrar", {"fato": "gosta de gatos"}, "ok"),
    ("ler_pagina", {}, "texto da página"),
    ("noticias", {}, "Nada encontrado."),
    ("definir_nome", {"nome": "x"}, "Essa função não existe."),
    ("desconhecida", {}, "Essa função não existe."),
])
def test_acoes_da_voz(tmp_path, nome, args, esperado):
    c, *_ = montar(tmp_path)
    assert vivo.Ferramentas(c).executar(nome, args) == esperado


def test_voz_sem_agenda_nao_tem_a_funcao(tmp_path):
    c, *_ = montar(tmp_path)
    c.agenda = None
    assert vivo.Ferramentas(c).executar("listar_compromissos", {}) == "Essa função não existe."


def test_voz_pagina_vazia(tmp_path):
    c, *_ = montar(tmp_path, pagina=Pagina(""))
    assert vivo.Ferramentas(c).executar("ler_pagina", {}) == "A página está vazia."


def test_quem_altera_e_quem_fica_bloqueado_iguais():
    voz = PADRAO.listar(canal="voz")
    assert sorted(f.nome for f in voz if f.altera) == CONTRATO["altera"]
    assert sorted(f.nome for f in voz if f.bloqueada_apos_internet) == CONTRATO["bloqueadas_apos_internet"]

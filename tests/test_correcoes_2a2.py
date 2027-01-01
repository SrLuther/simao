"""Regressões da etapa 2A.2: avisos da memória, fatos repetidos, confirmações e resultados de contas."""
import pytest

from simao import conversa
from simao.memoria import Memoria, mesmo_fato
from simao.numeros import e_conta, em_algarismos
from simao.voz import vivo
from tests.test_conversa import IA, nova

PEDIDO = "Lembre que eu gosto de café."


def resposta(dita, *fatos):
    return {"acao": "responder", "resposta": dita, "lembrar": list(fatos)}


def textos(memoria):
    return [f.texto for f in memoria.listar()]


# ---------------------------------------------------------------- F1: cada aviso uma vez só

def test_aviso_imitado_pelo_modelo_aparece_uma_vez(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta(f"Já lembrei! {conversa.NADA_NOVO}")))
    assert c.responder("Lembre que eu gosto de café. E me conte uma piada.").texto.count(conversa.NADA_NOVO) == 1


def test_aviso_imitado_em_conversa_comum_e_removido(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta(f"Bom dia! {conversa.NADA_NOVO}")))
    assert c.responder("bom dia").texto == "Bom dia!"


def test_historico_enviado_ao_modelo_nao_leva_o_aviso(tmp_path):
    ia = IA(resposta("Vou tentar."), resposta("Oi."))
    c, *_ = nova(tmp_path, ia)
    c.responder("Lembre que eu gosto de café. E me conte uma piada.")
    c.responder("oi, tudo bem?")
    assert not any(conversa.NADA_NOVO in m["content"] for m in ia.chamadas[1][0][1:])


# ---------------------------------------------------------------- F2: o mesmo fato escrito de outro jeito

@pytest.mark.parametrize("outro", ["gosta de cafe", "Gosto de café.", "  gosto   de CAFÉ! ", "eu gosto de café",
                                   "O usuário gosta de café", "gosto de café,"])
def test_variacoes_sao_o_mesmo_fato(tmp_path, outro):
    m = Memoria(tmp_path)
    m.adicionar("gosto de café")
    assert m.adicionar(outro) is None and len(m.listar()) == 1


@pytest.mark.parametrize("um,outro", [
    ("gosto de café", "não gosto de café"),
    ("gosto de café", "gosto de chá"),
    ("gosto de café", "gosto de café com leite"),
    ("a avó mora longe", "a avô mora longe"),
    ("adoro o país", "adoro o pais"),
    ("programa em C++", "programa em C"),
    ("programa em C#", "programa em C"),
    ("mede 2,5 metros", "mede 25 metros"),
    ("meu irmão gosta de café", "gosto de café"),
])
def test_informacoes_diferentes_nao_se_juntam(um, outro):
    assert not mesmo_fato(um, outro)


def test_registros_antigos_repetidos_nao_sao_apagados(tmp_path):
    arquivo = tmp_path / "memoria.json"
    arquivo.write_text('[{"id":"1","texto":"gosto de cafe","data":"2026-12-27"},'
                       '{"id":"2","texto":"gosta de cafe","data":"2026-12-28"}]', encoding="utf-8")
    antes = arquivo.read_text(encoding="utf-8")
    m = Memoria(tmp_path)
    assert m.adicionar("Gosto de café.") is None
    assert textos(m) == ["gosto de cafe", "gosta de cafe"] and arquivo.read_text(encoding="utf-8") == antes


# ---------------------------------------------------------------- F4 e F5: vale o resultado, não a frase do modelo

def test_fato_ja_guardado_sem_a_ia_mandar_nada(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA(resposta("Essa é nova para mim, já guardei!")))
    memoria.adicionar("gosta de cafe")
    assert c.responder(PEDIDO).texto == conversa.JA_SABIA
    assert len(memoria.listar()) == 1


def test_fato_ja_guardado_com_a_ia_dizendo_que_anotou_agora(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA(resposta("Anotado agora!", "gosta de café")))
    memoria.adicionar("gosto de café")
    assert c.responder(PEDIDO).texto == conversa.JA_SABIA


def test_nada_gravado_nao_vem_junto_de_anotado(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta("Anotado!")))
    assert c.responder(PEDIDO).texto == conversa.NADA_NOVO


def test_sensivel_recusado_pelo_proprio_modelo_sai_uma_mensagem_so(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta("Senhas eu não guardo!")))
    assert c.responder("Lembre que a senha do wifi é 1234").texto == conversa.NAO_GUARDO


def test_memoria_desligada_mesmo_sem_a_ia_mandar_o_fato(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta("Anotado!")), memoria_ligada=False)
    assert c.responder(PEDIDO).texto == conversa.MEMORIA_DESLIGADA


def test_gravou_mantem_o_jeito_do_modelo(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta("Anotado no bigode!", "gosto de café")))
    assert c.responder(PEDIDO).texto == "Anotado no bigode!"


def test_pergunta_sobre_o_que_ele_sabe_nao_vira_gravacao(tmp_path):
    c, _, memoria, _ = nova(tmp_path, IA(resposta("Lembro sim, você gosta de café.")))
    memoria.adicionar("gosto de café")
    assert c.responder("Lembra que eu gosto de café?").texto == "Lembro sim, você gosta de café."


@pytest.mark.parametrize("fato,esperado", [("gosta de cha", "ok"), ("Gosta de café.", conversa.JA_SABIA)])
def test_voz_distingue_gravado_de_ja_sabido(tmp_path, fato, esperado):
    c, _, memoria, _ = nova(tmp_path, IA())
    memoria.adicionar("gosto de café")
    assert vivo.Ferramentas(c).executar("lembrar", {"fato": fato}) == esperado


# ---------------------------------------------------------------- F3: contas em algarismos

@pytest.mark.parametrize("extenso,numero", [
    ("quatro mil trezentos e noventa e cinco vírgula sessenta e seis", "4395,66"),
    ("Quatro mil trezentos e noventa e cinco vírgula seis seis zero cinco quatro", "4395,66054"),
    ("três vírgula zero cinco", "3,05"),
    ("mil e um", "1001"),
    ("cento e vinte e três", "123"),
    ("dois milhões, trezentos mil", "2000000, 300000"),
    ("dois milhões trezentos mil e um", "2300001"),
    ("o resultado é quarenta.", "o resultado é 40."),
    ("somando dois e três dá cinco", "somando 2 e 3 dá 5"),
    ("foi um prazer, uma conta fácil", "foi um prazer, uma conta fácil"),
    ("deu 4395,66 mesmo", "deu 4395,66 mesmo"),
])
def test_por_extenso_vira_algarismo_sem_perder_precisao(extenso, numero):
    assert em_algarismos(extenso) == numero


@pytest.mark.parametrize("pedido,sim", [("calcule 989/222*987-23*6%", True), ("quanto é 15% de 80?", True),
                                        ("quanto dá 7 x 8", True), ("conte uma história com três gatos", False),
                                        ("oi", False)])
def test_reconhece_uma_conta(pedido, sim):
    assert e_conta(pedido) is sim


def test_resposta_de_conta_vai_para_o_chat_em_algarismos(tmp_path):
    dita = "Dá quatro mil trezentos e noventa e cinco vírgula sessenta e seis."
    c, *_ = nova(tmp_path, IA(resposta(dita)))
    assert c.responder("calcule 989/222*987-23*6%").texto == "Dá 4395,66."


def test_fora_de_conta_o_texto_nao_muda(tmp_path):
    c, *_ = nova(tmp_path, IA(resposta("Eram três gatos.")))
    assert c.responder("conte uma história").texto == "Eram três gatos."


def test_transcricao_ao_vivo_de_conta_vai_em_algarismos(tmp_path):
    c, *_ = nova(tmp_path, IA({"resposta": "quarenta"}))
    ferramentas = vivo.Ferramentas(c)
    assert ferramentas.no_chat("Deu quarenta.") == "Deu quarenta."
    ferramentas.executar("pensar", {"pergunta": "quanto é 5 x 8"})
    assert ferramentas.no_chat("Deu quarenta.") == "Deu 40."
    assert ferramentas.no_chat("Tenho dois gatos.") == "Tenho dois gatos."  # vale só para a resposta da conta


@pytest.mark.parametrize("instrucao", ["INSTRUCAO", "PENSADOR"])
def test_modelo_e_instruido_a_escrever_algarismos(instrucao):
    from simao.nucleo.basicas.consultas import PENSADOR
    assert "algarismos" in {"INSTRUCAO": conversa.INSTRUCAO, "PENSADOR": PENSADOR}[instrucao]

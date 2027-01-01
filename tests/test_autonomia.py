"""Etapa 2B.2: níveis de autonomia, tarefas com plano, controle, retomada e módulos."""
import hashlib
import json
import threading
from datetime import datetime

import pytest

from simao import cancelamento
from simao.agenda import Agenda
from simao.nucleo import Contexto, Ferramenta, Parametro, Resultado, catalogo_padrao
from simao.nucleo import modulos
from simao.nucleo.catalogo import Catalogo
from simao.nucleo.seguranca import Estado, Modo, Nivel, Resposta, Seguranca
from simao.nucleo.tarefas import Gerente, Situacao
from tests.test_conversa import IA, nova


class Dono:
    def __init__(self, *respostas, sempre=Resposta.NEGAR):
        self.respostas, self.pedidos, self.sempre = list(respostas), [], sempre

    def __call__(self, pedido):
        self.pedidos.append(pedido)
        return self.respostas.pop(0) if self.respostas else self.sempre


class Servicos:
    def __init__(self, seguranca, **extra):
        self.seguranca = seguranca
        self.__dict__.update(extra)


def politica(tmp_path, nivel=Nivel.OPERACIONAL, *respostas, sempre=Resposta.NEGAR):
    dono = Dono(*respostas, sempre=sempre)
    s = Seguranca(tmp_path / "permissoes.json", perguntar=dono, pastas_conhecidas=[tmp_path])
    s.definir_nivel(nivel)
    return s, dono


def ferramentas(**acoes):
    """Um catálogo de teste: cada ação é (função, extras do contrato)."""
    cat = Catalogo()
    for nome, (funcao, extra) in acoes.items():
        extra = {"altera": True, "permissoes": ("internet",), **extra}
        cat.registrar(Ferramenta(nome, f"Fazer {nome}", "teste", funcao,
                                 parametros=(Parametro("x", "o quê"),), **extra))
    return cat


def feito(registro, nome):
    return lambda c, a: registro.append(nome) or Resultado(f"{nome} ok")


def gerente(tmp_path, s, cat, **extra):
    servicos = Servicos(s, **extra)
    return Gerente(tmp_path / "tarefas.json", cat, lambda: servicos, s)


def passos(*nomes, **extra):
    return [{"ferramenta": n, "parametros": {"x": n}, "porque": f"preciso de {n}", **extra} for n in nomes]


def estados(tarefa):
    return [p.estado for p in tarefa.passos]


# níveis

def test_nivel_padrao_e_o_operacional_e_fica_gravado(tmp_path):
    s = Seguranca(tmp_path / "permissoes.json")
    assert s.nivel == Nivel.OPERACIONAL and len(Nivel) == 5
    s.definir_nivel(Nivel.ASSISTIDO)
    assert Seguranca(tmp_path / "permissoes.json").nivel == Nivel.ASSISTIDO
    s.restaurar()
    assert s.nivel == Nivel.OPERACIONAL


def test_arquivo_estragado_cai_no_consultivo(tmp_path):
    (tmp_path / "permissoes.json").write_text("{lixo", encoding="utf-8")
    assert Seguranca(tmp_path / "permissoes.json").nivel == Nivel.CONSULTIVO


@pytest.mark.parametrize("nivel, roda, perguntas", [
    (Nivel.CONSULTIVO, False, 0), (Nivel.ASSISTIDO, False, 1), (Nivel.OPERACIONAL, True, 0),
    (Nivel.PROATIVO, True, 0), (Nivel.AUTONOMO, True, 0)])
def test_cada_nivel_na_acao_que_tem_efeito(tmp_path, nivel, roda, perguntas):
    s, dono = politica(tmp_path, nivel)
    registro = []
    r = ferramentas(agir=(feito(registro, "agir"), {})).executar("agir", {}, Contexto(Servicos(s)))
    assert (r.ok, bool(registro), len(dono.pedidos)) == (roda, roda, perguntas)


def test_consultivo_ainda_consulta_e_guarda_o_que_e_do_simao(tmp_path):
    s, _ = politica(tmp_path, Nivel.CONSULTIVO)
    registro = []
    cat = ferramentas(ver=(feito(registro, "ver"), {"altera": False}),
                      nota=(feito(registro, "nota"), {"interna": True}))
    assert cat.executar("ver", {}, Contexto(Servicos(s))).ok
    assert cat.executar("nota", {}, Contexto(Servicos(s))).ok
    assert registro == ["ver", "nota"]


def test_nenhum_nivel_ignora_a_politica(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    s.definir_modo("internet", Modo.NEGAR)
    registro = []
    r = ferramentas(agir=(feito(registro, "agir"), {})).executar("agir", {}, Contexto(Servicos(s)))
    assert not r.ok and registro == []


# plano

def test_plano_guarda_objetivo_passos_e_permissoes(tmp_path):
    s, _ = politica(tmp_path)
    cat = ferramentas(a=(feito([], "a"), {}), b=(feito([], "b"), {}))
    g = gerente(tmp_path, s, cat)
    t = g.criar("fazer a e b", [*passos("a"), {**passos("b")[0], "depende": [1]}])
    assert t.id and t.objetivo == "fazer a e b" and t.situacao == Situacao.PLANEJADA
    assert estados(t) == [Estado.PLANEJADA, Estado.PLANEJADA]
    assert t.passos[1].depende == [1] and t.permissoes == ["internet"]
    assert "preciso de a" in g.explicar(t.id)


@pytest.mark.parametrize("plano", [
    [], passos("inventada"), passos("a") * 9, [{"ferramenta": "a", "parametros": {"x": "y" * 30_000}}],
    [{**passos("a")[0], "depende": [5]}]])
def test_plano_invalido_e_recusado_inteiro(tmp_path, plano):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    with pytest.raises(ValueError):
        g.criar("objetivo", plano)
    assert g.listar() == []


def test_o_modelo_nao_confirma_no_lugar_do_dono(tmp_path):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, catalogo_padrao(), agenda=None)
    t = g.criar("desmarque o dentista", [
        {"ferramenta": "desmarcar_compromisso", "parametros": {"termo": "dentista", "confirmado": "true"}}])
    assert "confirmado" not in t.passos[0].parametros


def test_acesso_remoto_no_plano_exige_que_o_dono_tenha_pedido(tmp_path):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, catalogo_padrao())
    with pytest.raises(ValueError):
        g.criar("arrume minha manhã", [{"ferramenta": "ligar_acesso_remoto"}])


# execução e aprovação do plano

def test_operacional_pede_aprovacao_do_plano_uma_vez(tmp_path):
    s, dono = politica(tmp_path, Nivel.OPERACIONAL, Resposta.ESTA_VEZ)
    registro = []
    g = gerente(tmp_path, s, ferramentas(a=(feito(registro, "a"), {}), b=(feito(registro, "b"), {})))
    t = g.executar(g.criar("a e b", passos("a", "b")).id)
    assert registro == ["a", "b"] and t.situacao == Situacao.CONCLUIDA and len(dono.pedidos) == 1
    assert "1." in dono.pedidos[0].operacao and "2." in dono.pedidos[0].operacao
    assert t.passos[0].operacao and "a ok" in t.passos[0].resultado


def test_plano_recusado_nao_faz_nada(tmp_path):
    s, _ = politica(tmp_path)
    registro = []
    g = gerente(tmp_path, s, ferramentas(a=(feito(registro, "a"), {})))
    t = g.executar(g.criar("a", passos("a")).id)
    assert registro == [] and t.situacao == Situacao.CANCELADA


def test_autonomo_nao_pede_aprovacao_do_plano_e_consultivo_nao_roda(tmp_path):
    s, dono = politica(tmp_path, Nivel.AUTONOMO)
    registro = []
    g = gerente(tmp_path, s, ferramentas(a=(feito(registro, "a"), {})))
    assert g.executar(g.criar("a", passos("a")).id).situacao == Situacao.CONCLUIDA and dono.pedidos == []
    s.definir_nivel(Nivel.CONSULTIVO)
    t = g.executar(g.criar("a", passos("a")).id)
    assert registro == ["a"] and t.situacao == Situacao.PLANEJADA


def test_dependencia_que_falhou_bloqueia_o_passo_e_a_tarefa_fica_parcial(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    registro = []
    cat = ferramentas(a=(feito(registro, "a"), {}), ruim=(lambda c, a: Resultado("não deu", ok=False), {}),
                      b=(feito(registro, "b"), {}))
    g = gerente(tmp_path, s, cat)
    t = g.executar(g.criar("x", [*passos("a"), *passos("ruim"), {**passos("b")[0], "depende": [2]}]).id)
    assert estados(t) == [Estado.CONCLUIDA, Estado.FALHOU, Estado.BLOQUEADA]
    assert registro == ["a"] and t.situacao == Situacao.PARCIAL


def test_resultado_nao_confirmado_nao_vira_concluido(tmp_path):
    """A agenda pergunta "para que dia?" sem falhar; a verificação mostra que nada foi marcado."""
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    agenda = Agenda(tmp_path)
    g = gerente(tmp_path, s, catalogo_padrao(), agenda=agenda)
    t = g.executar(g.criar("marcar", [{"ferramenta": "marcar_compromisso", "parametros": {"termo": "x"}}]).id)
    assert estados(t) == [Estado.FALHOU] and "dia" in t.passos[0].resultado and agenda.listar() == []


def test_resultado_confirmado_guarda_a_evidencia(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    agenda = Agenda(tmp_path, agora=lambda: datetime(2026, 12, 29, 9))
    g = gerente(tmp_path, s, catalogo_padrao(), agenda=agenda)
    t = g.executar(g.criar("marcar", [{"ferramenta": "marcar_compromisso",
                                       "parametros": {"termo": "dentista", "quando": "2026-12-30T10:00"}}]).id)
    assert estados(t) == [Estado.CONCLUIDA] and t.passos[0].verificado is True


# controles

def test_pausar_e_continuar_sem_repetir(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    registro, g = [], None

    def pausa_no_meio(c, a):
        registro.append("a")
        g.pausar(g.atual().id)
        return Resultado("ok")

    g = gerente(tmp_path, s, ferramentas(a=(pausa_no_meio, {}), b=(feito(registro, "b"), {})))
    ident = g.criar("a e b", passos("a", "b")).id
    t = g.executar(ident)
    assert t.situacao == Situacao.PAUSADA and estados(t) == [Estado.CONCLUIDA, Estado.PLANEJADA]
    assert g.executar(ident).situacao == Situacao.CONCLUIDA and registro == ["a", "b"]


def test_cancelar_nao_promete_parar_o_que_ja_esta_rodando(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    registro, dentro, solta = [], threading.Event(), threading.Event()

    def demorado(c, a):
        dentro.set()
        solta.wait(5)
        registro.append("a")
        return Resultado("ok")

    g = gerente(tmp_path, s, ferramentas(a=(demorado, {}), b=(feito(registro, "b"), {})))
    ident = g.criar("a e b", passos("a", "b")).id
    g.iniciar(ident)
    assert dentro.wait(5)
    aviso = g.cancelar(ident)
    assert "ainda está em andamento" in aviso and g.obter(ident).situacao == Situacao.CANCELANDO
    solta.set()
    g.aguardar(5)
    t = g.obter(ident)
    assert t.situacao == Situacao.CANCELADA and registro == ["a"]
    assert estados(t) == [Estado.CONCLUIDA, Estado.CANCELADA]  # o que terminou aparece como feito


def test_interromper_para_o_passo_que_aceita_parar_e_deixa_retomar(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    dentro = threading.Event()

    def interrompivel(c, a):
        dentro.set()
        while not cancelamento.cancelada():
            pass
        cancelamento.conferir()

    g = gerente(tmp_path, s, ferramentas(a=(interrompivel, {})))
    ident = g.criar("a", passos("a")).id
    g.iniciar(ident)
    assert dentro.wait(5)
    g.interromper(ident)
    g.aguardar(5)
    assert g.obter(ident).situacao == Situacao.PAUSADA and estados(g.obter(ident)) == [Estado.CANCELADA]


def test_progresso(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    ident = g.criar("a", passos("a")).id
    assert "0 de 1" in g.progresso(ident)
    g.executar(ident)
    assert "1 de 1" in g.progresso(ident)


def test_continuar_no_consultivo_diz_que_nao_executa(tmp_path):
    s, _ = politica(tmp_path, Nivel.CONSULTIVO)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    assert "consultivo" in g.continuar(g.criar("a", passos("a")).id)


def test_avisos_saem_com_acento_e_apontam_onde_ver(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    avisos = []
    g.avisar = avisos.append
    g.executar(g.criar("a", passos("a")).id)
    assert "concluída" in avisos[-1] and "em Tarefas" in avisos[-1]


def test_conferencia_do_acesso_remoto_respeita_a_permissao(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    s.definir_modo("servidores", Modo.NEGAR)
    pedidos = []

    class Remoto:
        def pedir(self, acao):
            pedidos.append(acao)
            return "O acesso remoto está desligado."

    desligar = catalogo_padrao().obter("desligar_acesso_remoto")
    assert desligar.verificar(Contexto(Servicos(s, remoto=Remoto())), {}) is None and pedidos == []


def test_datas_aparecem_como_se_fala_e_cancelada_nao_diz_que_falta(tmp_path):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    ident = g.criar("a", [{"ferramenta": "a", "parametros": {"x": "2026-12-30T15:00"}}]).id
    assert "30/12/2026 às 15:00" in g.explicar(ident) and "2026-12-30T" not in g.explicar(ident)
    assert "Falta" in g.progresso(ident)
    g.cancelar(ident)
    assert "Falta" not in g.progresso(ident)


# retomada depois de o programa fechar

def interrompida(tmp_path, s, cat, **extra):
    """Uma tarefa que o programa deixou no meio do primeiro passo."""
    g = gerente(tmp_path, s, cat, **extra)
    g.criar("x", passos("a", "b"))
    dados = json.loads((tmp_path / "tarefas.json").read_text(encoding="utf-8"))
    dados["tarefas"][0]["situacao"] = "em_execucao"
    dados["tarefas"][0]["passos"][0]["estado"] = "em_execucao"
    (tmp_path / "tarefas.json").write_text(json.dumps(dados), encoding="utf-8")
    return gerente(tmp_path, s, cat, **extra)


@pytest.mark.parametrize("verificou, rodou, final", [
    (True, ["b"], Situacao.CONCLUIDA), (False, ["a", "b"], Situacao.CONCLUIDA), (None, [], Situacao.PAUSADA)])
def test_retomada_verifica_antes_de_repetir(tmp_path, verificou, rodou, final):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    registro = []

    def verificar(ctx, args):
        return True if "a" in registro else verificou

    cat = ferramentas(a=(feito(registro, "a"), {"verificar": verificar}), b=(feito(registro, "b"), {}))
    g = interrompida(tmp_path, s, cat)
    t = g.listar()[0]
    assert t.situacao == Situacao.PAUSADA and t.passos[0].estado == Estado.INDETERMINADA
    assert g.executar(t.id).situacao == final and registro == rodou


def test_o_dono_decide_o_passo_que_nao_da_para_verificar(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    registro = []
    cat = ferramentas(a=(feito(registro, "a"), {}), b=(feito(registro, "b"), {}))
    g = interrompida(tmp_path, s, cat)
    ident = g.listar()[0].id
    g.resolver(ident, 1, feito=True)
    assert g.executar(ident).situacao == Situacao.CONCLUIDA and registro == ["b"]


def test_arquivo_de_tarefas_estragado_nao_retoma_nada(tmp_path):
    (tmp_path / "tarefas.json").write_text("{lixo", encoding="utf-8")
    s, _ = politica(tmp_path)
    assert gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {}))).listar() == []


def test_dado_sensivel_nao_vai_para_o_arquivo(tmp_path):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    with pytest.raises(ValueError):
        g.criar("minha senha é 1234", passos("a"))
    with pytest.raises(ValueError):
        g.criar("anote", [{"ferramenta": "a", "parametros": {"x": "a senha do banco é 1234"}}])


def test_data_nao_e_confundida_com_documento(tmp_path):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    assert g.criar("dia 30/12/2026", [{"ferramenta": "a", "parametros": {"x": "2026-12-30T10:00"}}])
    with pytest.raises(ValueError):
        g.criar("cpf", [{"ferramenta": "a", "parametros": {"x": "123.456.789-09"}}])


# permissão "durante esta tarefa"

def test_liberacao_da_tarefa_vale_nela_e_acaba_com_ela(tmp_path):
    s, dono = politica(tmp_path, Nivel.AUTONOMO, Resposta.TAREFA)
    s.definir_modo("internet", Modo.PERGUNTAR)
    registro = []
    g = gerente(tmp_path, s, ferramentas(a=(feito(registro, "a"), {}), b=(feito(registro, "b"), {})))
    t = g.executar(g.criar("a e b", passos("a", "b")).id)
    assert t.situacao == Situacao.CONCLUIDA and len(dono.pedidos) == 1
    assert not s.permitido("internet")


# auditoria

def test_historico_traz_a_tarefa_e_o_erro_sem_parametros(tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    g = gerente(tmp_path, s, ferramentas(ruim=(lambda c, a: Resultado("não deu", ok=False, codigo="fonte"), {})))
    t = g.executar(g.criar("objetivo-secreto", passos("ruim")).id)
    item = s.historico()[-1]
    assert item["tarefa"] == t.id and item["erro"] == "fonte"
    assert "objetivo-secreto" not in (tmp_path / "permissoes.json").read_text(encoding="utf-8")


# rotinas

def rotina(tmp_path, nivel):
    s, dono = politica(tmp_path, Nivel.AUTONOMO)
    registro = []
    g = gerente(tmp_path, s, ferramentas(a=(feito(registro, "a"), {})))
    ident = g.criar("a", passos("a")).id
    g.executar(ident)
    g.tornar_rotina(ident, "08:00")
    s.definir_nivel(nivel)
    return s, dono, g, registro


def test_rotina_roda_uma_vez_por_dia_na_hora_e_so_do_nivel_4_em_diante(tmp_path):
    _, _, g, registro = rotina(tmp_path, Nivel.PROATIVO)
    assert g.rodar_rotinas(datetime(2026, 12, 30, 7, 59)) == []
    assert len(g.rodar_rotinas(datetime(2026, 12, 30, 8, 1))) == 1
    g.aguardar(5)
    assert g.rodar_rotinas(datetime(2026, 12, 30, 8, 2)) == [] and registro == ["a", "a"]
    assert g.rodar_rotinas(datetime(2026, 12, 31, 13, 0)) == []  # horário já longe: não dispara


def test_rotina_nao_roda_no_nivel_3(tmp_path):
    _, _, g, registro = rotina(tmp_path, Nivel.OPERACIONAL)
    assert g.rodar_rotinas(datetime(2026, 12, 30, 8, 1)) == [] and registro == ["a"]


def test_rotina_nunca_abre_pergunta(tmp_path):
    s, dono, g, registro = rotina(tmp_path, Nivel.PROATIVO)
    s.definir_modo("internet", Modo.PERGUNTAR)
    [nova_tarefa] = g.rodar_rotinas(datetime(2026, 12, 30, 8, 1))
    g.aguardar(5)
    assert dono.pedidos == [] and registro == ["a"]
    assert estados(g.obter(nova_tarefa)) == [Estado.BLOQUEADA]


def test_so_tarefa_concluida_vira_rotina(tmp_path):
    s, _ = politica(tmp_path)
    g = gerente(tmp_path, s, ferramentas(a=(feito([], "a"), {})))
    with pytest.raises(ValueError):
        g.tornar_rotina(g.criar("a", passos("a")).id, "08:00")


# pedido pela conversa

def com_tarefas(tmp_path, *respostas, nivel=Nivel.AUTONOMO):
    s, dono = politica(tmp_path, nivel)
    c, *_ = nova(tmp_path, IA(*respostas))
    c.seguranca, c.agenda = s, Agenda(tmp_path, agora=lambda: datetime(2026, 12, 29, 9))
    c.tarefas = Gerente(tmp_path / "tarefas.json", c.catalogo, lambda: c, s)
    return c


PLANO = {"passos": [{"ferramenta": "marcar_compromisso", "porque": "lembrar",
                     "parametros": {"termo": "dentista", "quando": "2026-12-30T10:00"}}]}


def test_pedido_de_tarefa_gera_plano_e_executa(tmp_path):
    c = com_tarefas(tmp_path, PLANO)
    fala = c.responder("Tarefa: marque o dentista amanhã às 10")
    c.tarefas.aguardar(5)
    assert "marcar" in fala.texto.lower() and c.tarefas.listar()[0].situacao == Situacao.CONCLUIDA
    assert len(c.agenda.listar()) == 1


def test_no_consultivo_so_sugere(tmp_path):
    c = com_tarefas(tmp_path, PLANO, nivel=Nivel.CONSULTIVO)
    fala = c.responder("Planeje a tarefa: marcar o dentista amanhã às 10")
    c.tarefas.aguardar(5)
    assert "não vou executar" in fala.texto and c.agenda.listar() == []


def test_controle_da_tarefa_pela_conversa_nao_vai_ao_modelo(tmp_path):
    c = com_tarefas(tmp_path, PLANO)
    c.responder("Tarefa: marque o dentista amanhã às 10")
    c.tarefas.aguardar(5)
    chamadas = len(c.ia.chamadas)
    assert "1 de 1" in c.responder("como está a tarefa?").texto
    assert len(c.ia.chamadas) == chamadas


# módulos

def manifesto(tmp_path, **mudancas):
    pacote = tmp_path / "modulo.zip"
    pacote.write_bytes(b"conteudo")
    dados = {"nome": "exemplo", "versao": "1.0", "origem": "https://exemplo.invalid/modulo",
             "descricao": "Um exemplo", "pacote": "modulo.zip",
             "sha256": hashlib.sha256(b"conteudo").hexdigest(), "dependencias": ["requests"],
             "permissoes": ["internet"], **mudancas}
    arquivo = tmp_path / "manifesto.json"
    arquivo.write_text(json.dumps(dados), encoding="utf-8")
    return arquivo


def test_avaliacao_confere_integridade_e_lista_riscos(tmp_path):
    a = modulos.avaliar(manifesto(tmp_path))
    assert a.integro and a.permissoes == ["internet"] and a.dependencias == ["requests"] and a.riscos


@pytest.mark.parametrize("mudanca", [
    {"sha256": "0" * 64}, {"pacote": "../fora.zip"}, {"permissoes": ["mudar_seguranca"]}, {"nome": ""},
    {"origem": "http://sem-cifra.invalid"}])
def test_avaliacao_recusa(tmp_path, mudanca):
    assert not modulos.avaliar(manifesto(tmp_path, **mudanca)).integro


def test_instalar_e_executar_sao_autorizacoes_separadas_e_nada_roda(tmp_path):
    s, dono = politica(tmp_path, Nivel.AUTONOMO, sempre=Resposta.ESTA_VEZ)
    registro = modulos.Registro(tmp_path / "modulos.json", s)
    a = modulos.avaliar(manifesto(tmp_path))
    with pytest.raises(modulos.Recusado):  # a permissão de instalar nasce negada
        registro.autorizar_instalacao(a)
    s.definir_modo("instalar_modulos", Modo.PERGUNTAR)
    with pytest.raises(modulos.Recusado):
        registro.autorizar_execucao("exemplo")
    registro.autorizar_instalacao(a)
    assert registro.situacao("exemplo") == (True, False) and len(dono.pedidos) == 1
    registro.autorizar_execucao("exemplo")
    assert registro.situacao("exemplo") == (True, True) and len(dono.pedidos) == 2
    assert not hasattr(registro, "executar")

"""Etapa 2B.1: nada com efeito passa sem a política de segurança."""
import json
import os
import subprocess
import threading

import pytest

from simao import cancelamento
from simao.nucleo import Contexto, Ferramenta, Parametro, Resultado, Risco, catalogo_padrao
from simao.nucleo.catalogo import Catalogo
from simao.nucleo.seguranca import CENTRAIS, Estado, Modo, Resposta, Seguranca


class Dono:
    """Quem responde à pergunta de autorização."""

    def __init__(self, *respostas):
        self.respostas, self.pedidos = list(respostas), []

    def __call__(self, pedido):
        self.pedidos.append(pedido)
        return self.respostas.pop(0) if self.respostas else Resposta.NEGAR


class Servicos:
    agenda = None

    def __init__(self, seguranca):
        self.seguranca, self.abertas = seguranca, []

    def abrir_pasta(self, nome):
        self.abertas.append(nome)
        return f"Abri a pasta {nome}."


def seguranca(tmp_path, *respostas, **extra):
    conhecida = tmp_path / "Downloads"
    conhecida.mkdir(exist_ok=True)
    dono = Dono(*respostas)
    s = Seguranca(tmp_path / "permissoes.json", perguntar=dono, pastas_conhecidas=[conhecida], **extra)
    return s, dono


def abrir(s, pasta):
    servicos = Servicos(s)
    r = catalogo_padrao().executar("abrir_pasta", {"nome": str(pasta)}, Contexto(servicos))
    return r, servicos.abertas


def pasta(tmp_path, nome):
    p = tmp_path / nome
    p.mkdir(parents=True, exist_ok=True)
    return p


def usar(s, permissoes, risco=Risco.BAIXO, **extra):
    """Roda uma ferramenta de teste que pede estas permissões; devolve o resultado e se houve efeito."""
    feitos = []
    cat = Catalogo()
    cat.registrar(Ferramenta("teste", "Testar", "teste", lambda c, a: feitos.append(1) or Resultado("ok"),
                             permissoes=permissoes, risco=risco, **extra))
    return cat.executar("teste", {}, Contexto(Servicos(s))), bool(feitos)


def test_as_14_permissoes_existem():
    assert len(CENTRAIS) == 14


def test_pasta_conhecida_abre_sem_perguntar(tmp_path):
    s, dono = seguranca(tmp_path)
    r, abertas = abrir(s, tmp_path / "Downloads")
    assert r.ok and len(abertas) == 1 and dono.pedidos == []


def test_outra_pasta_pergunta_e_negar_nao_abre(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.NEGAR)
    alvo = pasta(tmp_path, "projeto")
    r, abertas = abrir(s, alvo)
    assert (r.ok, r.codigo) == (False, "negada") and abertas == []
    pedido = dono.pedidos[0]
    assert pedido.pasta == os.path.realpath(alvo) and pedido.permissao == "ler_arquivos"
    assert pedido.finalidade and pedido.operacao and pedido.riscos
    assert r.estado == Estado.CANCELADA


def test_so_esta_vez_pergunta_de_novo(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.ESTA_VEZ, Resposta.NEGAR)
    alvo = pasta(tmp_path, "projeto")
    assert abrir(s, alvo)[0].ok
    assert not abrir(s, alvo)[0].ok and len(dono.pedidos) == 2


def test_sessao_vale_para_subpastas_e_nao_fica_gravada(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.SESSAO)
    alvo = pasta(tmp_path, "projeto")
    assert abrir(s, alvo)[0].ok
    s.nova_tarefa()
    assert abrir(s, pasta(tmp_path, "projeto/sub"))[0].ok and len(dono.pedidos) == 1
    assert not abrir(seguranca(tmp_path)[0], alvo)[0].ok  # outra abertura do programa


def test_tarefa_acaba_no_pedido_seguinte(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.TAREFA, Resposta.NEGAR)
    alvo = pasta(tmp_path, "projeto")
    assert abrir(s, alvo)[0].ok and abrir(s, alvo)[0].ok
    s.nova_tarefa()
    assert not abrir(s, alvo)[0].ok and len(dono.pedidos) == 2


def test_permanente_fica_gravada_ate_revogar(tmp_path):
    s, _ = seguranca(tmp_path, Resposta.SEMPRE)
    alvo = pasta(tmp_path, "projeto")
    assert abrir(s, alvo)[0].ok
    outra, dono = seguranca(tmp_path)
    assert abrir(outra, alvo)[0].ok and dono.pedidos == []
    outra.remover_pasta("ler_arquivos", os.path.realpath(alvo))
    assert not abrir(outra, alvo)[0].ok and len(dono.pedidos) == 1


def test_negar_sempre_nao_pergunta_mais(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.NEGAR_SEMPRE)
    alvo = pasta(tmp_path, "projeto")
    abrir(s, alvo)
    r, abertas = abrir(s, alvo)
    assert r.estado == Estado.BLOQUEADA and abertas == [] and len(dono.pedidos) == 1


def test_negacao_vence_pasta_conhecida_e_autorizacao_de_cima(tmp_path):
    s, _ = seguranca(tmp_path)
    s.definir_pasta("ler_arquivos", tmp_path, True)
    s.definir_pasta("ler_arquivos", tmp_path / "Downloads", False)
    assert not abrir(s, pasta(tmp_path, "Downloads/x"))[0].ok


def test_ponto_de_juncao_nao_fura_a_restricao(tmp_path):
    s, dono = seguranca(tmp_path)
    fora = pasta(tmp_path, "segredo")
    atalho = tmp_path / "Downloads" / "atalho"
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(atalho), str(fora)], check=True, capture_output=True)
    else:
        atalho.symlink_to(fora, target_is_directory=True)
    r, abertas = abrir(s, atalho)
    assert not r.ok and abertas == [] and dono.pedidos[0].pasta == os.path.realpath(fora)


def test_pontos_nao_furam_a_restricao(tmp_path):
    s, dono = seguranca(tmp_path)
    pasta(tmp_path, "segredo")
    r, abertas = abrir(s, str(tmp_path / "Downloads") + os.sep + ".." + os.sep + "segredo")
    assert not r.ok and abertas == [] and len(dono.pedidos) == 1


def test_sem_tela_para_perguntar_nega(tmp_path):
    s = Seguranca(pastas_conhecidas=[])
    r, abertas = abrir(s, pasta(tmp_path, "projeto"))
    assert r.codigo == "negada" and abertas == []


def test_pasta_que_nao_abriu_nao_conta_como_feita(tmp_path):
    s, _ = seguranca(tmp_path)
    servicos = Servicos(s)
    servicos.abrir_pasta = lambda nome: "O Windows não deixou abrir a pasta."
    r = catalogo_padrao().executar("abrir_pasta", {"nome": str(tmp_path / "Downloads")}, Contexto(servicos))
    assert not r.ok and r.estado == Estado.FALHOU


@pytest.mark.parametrize("permissao", ["criar_arquivos", "alterar_arquivos", "excluir_arquivos",
                                       "mover_arquivos", "executar_comandos", "area_transferencia",
                                       "instalar_modulos", "inventada"])
def test_sem_uso_hoje_vem_negada(tmp_path, permissao):
    s, dono = seguranca(tmp_path, Resposta.SEMPRE)
    r, feito = usar(s, (permissao,))
    assert r.codigo == "negada" and not feito and dono.pedidos == []


def test_autorizar_leitura_nao_autoriza_escrita_nem_exclusao(tmp_path):
    s, _ = seguranca(tmp_path)
    s.definir_modo("ler_arquivos", Modo.PERMITIR)
    s.definir_modo("alterar_arquivos", Modo.PERMITIR)
    assert s.modo("alterar_arquivos") == Modo.PERMITIR
    assert s.modo("excluir_arquivos") == Modo.NEGAR and s.modo("criar_arquivos") == Modo.NEGAR


def test_arquivo_sem_pasta_conferida_nao_passa(tmp_path):
    s, _ = seguranca(tmp_path)
    s.definir_modo("excluir_arquivos", Modo.PERMITIR)
    r, feito = usar(s, ("excluir_arquivos",))  # não diz o que vai apagar
    assert r.codigo == "negada" and not feito


def test_revogar_impede_a_proxima(tmp_path):
    s, _ = seguranca(tmp_path)
    assert usar(s, ("internet",))[1]
    s.definir_modo("internet", Modo.NEGAR)
    r, feito = usar(s, ("internet",))
    assert not feito and "internet" in r.texto.lower()


def test_perguntar_e_revogar_apagam_o_que_foi_dado_na_sessao(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.SESSAO)
    s.definir_modo("internet", Modo.PERGUNTAR)
    assert usar(s, ("internet",))[1] and usar(s, ("internet",))[1] and len(dono.pedidos) == 1
    assert s.permitido("internet")
    s.definir_modo("internet", Modo.NEGAR)
    assert not s.permitido("internet") and not usar(s, ("internet",))[1]


def test_risco_alto_confirma_sempre_e_critico_nunca_roda(tmp_path):
    s, dono = seguranca(tmp_path, Resposta.ESTA_VEZ, Resposta.NEGAR)
    assert usar(s, (), risco=Risco.ALTO)[1]
    assert not usar(s, (), risco=Risco.ALTO)[1] and len(dono.pedidos) == 2
    assert dono.pedidos[0].respostas == (Resposta.ESTA_VEZ, Resposta.NEGAR)
    r, feito = usar(s, (), risco=Risco.R4)
    assert not feito and r.estado == Estado.BLOQUEADA and len(dono.pedidos) == 2


def test_quem_ja_confirma_nao_pergunta_duas_vezes(tmp_path):
    s, dono = seguranca(tmp_path)
    assert usar(s, (), risco=Risco.ALTO, confirmacao=True)[1] and dono.pedidos == []


def test_desligar_acesso_remoto_e_sempre_permitido(tmp_path):
    s, _ = seguranca(tmp_path)
    for nome in CENTRAIS:
        s.definir_modo(nome, Modo.NEGAR)
    s.bloquear_ferramenta("desligar_acesso_remoto", True)
    servicos = Servicos(s)
    servicos.remoto = type("R", (), {"pedir": lambda self, a: "Desliguei."})()
    assert catalogo_padrao().executar("desligar_acesso_remoto", {}, Contexto(servicos)).ok


def test_ferramenta_bloqueada(tmp_path):
    s, _ = seguranca(tmp_path)
    s.bloquear_ferramenta("abrir_pasta", True)
    r, abertas = abrir(s, tmp_path / "Downloads")
    assert r.codigo == "negada" and abertas == []


def test_arquivo_corrompido_nega_tudo_ate_restaurar(tmp_path):
    (tmp_path / "permissoes.json").write_text("{quebrado", encoding="utf-8")
    s, dono = seguranca(tmp_path, Resposta.SEMPRE)
    assert s.corrompido and not abrir(s, tmp_path / "Downloads")[0].ok and dono.pedidos == []
    assert not seguranca(tmp_path)[0].permitido("microfone")  # continua assim na próxima abertura
    s.restaurar()
    assert abrir(s, tmp_path / "Downloads")[0].ok and s.permitido("microfone")


def test_valor_desconhecido_no_arquivo_nega(tmp_path):
    (tmp_path / "permissoes.json").write_text(json.dumps({"modos": {"internet": "talvez"}}), encoding="utf-8")
    assert seguranca(tmp_path)[0].modo("internet") == Modo.NEGAR


def test_restaurar_volta_ao_padrao_e_guarda_o_historico(tmp_path):
    s, _ = seguranca(tmp_path, Resposta.SEMPRE)
    abrir(s, pasta(tmp_path, "projeto"))
    s.definir_modo("internet", Modo.NEGAR)
    s.restaurar()
    assert s.modo("internet") == Modo.PERMITIR and s.regras_de_pasta() == [] and s.historico()


def test_historico_sem_conteudo(tmp_path):
    s, _ = seguranca(tmp_path)
    cat = Catalogo()
    cat.registrar(Ferramenta("teste", "Testar", "teste", lambda c, a: Resultado("resultado-secreto"),
                             parametros=(Parametro("t", "t"),), altera=True, permissoes=("internet",)))
    cat.executar("teste", {"t": "pedido-secreto"}, Contexto(Servicos(s)))
    (item,) = s.historico()
    assert item["ferramenta"] == "teste" and item["estado"] == "concluida" and item["operacao"]
    assert item["risco"] == "R1" and "duracao_ms" in item and item["data"]
    assert "secreto" not in (tmp_path / "permissoes.json").read_text(encoding="utf-8")


def test_historico_tem_limite(tmp_path):
    s, _ = seguranca(tmp_path)
    s.bloquear_ferramenta("abrir_pasta", True)
    for _ in range(250):
        abrir(s, tmp_path / "Downloads")
    assert len(s.historico()) == 200


def test_falha_no_meio_de_acao_com_efeito_e_indeterminada(tmp_path):
    def quebra(c, a):
        raise RuntimeError

    s, _ = seguranca(tmp_path)
    cat = Catalogo()
    cat.registrar(Ferramenta("teste", "Testar", "teste", quebra, altera=True, permissoes=("internet",)))
    assert cat.executar("teste", {}, Contexto(Servicos(s))).estado == Estado.INDETERMINADA


def test_cancelamento_atravessa_a_autorizacao(tmp_path):
    def cancela(pedido):
        raise cancelamento.Cancelada

    s = Seguranca(perguntar=cancela, pastas_conhecidas=[])
    with pytest.raises(cancelamento.Cancelada):
        abrir(s, pasta(tmp_path, "projeto"))
    assert s.historico()[-1]["estado"] == "cancelada"


def test_nao_executa_se_cancelaram_enquanto_perguntava(tmp_path):
    evento = threading.Event()

    def responde(pedido):
        evento.set()
        return Resposta.ESTA_VEZ

    s = Seguranca(perguntar=responde, pastas_conhecidas=[])
    cancelamento.usar(evento)
    try:
        with pytest.raises(cancelamento.Cancelada):
            abrir(s, pasta(tmp_path, "projeto"))
    finally:
        cancelamento.usar(threading.Event())


def test_sem_captura_de_tela_le_so_o_texto(tmp_path):
    class Pagina:
        def texto_atual(self):
            return "texto"

        def captura_png(self):
            return b"png"

    s, _ = seguranca(tmp_path)
    servicos = Servicos(s)
    servicos.pagina = Pagina()
    cat = catalogo_padrao()
    assert cat.executar("ler_pagina", {}, Contexto(servicos)).imagem == b"png"
    s.definir_modo("captura_tela", Modo.NEGAR)
    r = cat.executar("ler_pagina", {}, Contexto(servicos))
    assert r.ok and r.imagem is None


def test_a_conversa_nasce_protegida(tmp_path):
    from tests.test_conversa import IA, nova

    alvo = pasta(tmp_path, "projeto")
    c, *_ = nova(tmp_path, IA({"acao": "abrir_pasta", "termo": str(alvo)}))
    abertas = []
    c.abrir_pasta = abertas.append
    assert "autoriza" in c.responder("abra a pasta").texto.lower() and abertas == []


def test_esperar_a_resposta_nao_gasta_o_prazo_da_voz(tmp_path):
    import asyncio
    import time

    from simao.voz.acoes import Acoes

    def demora(pedido):
        time.sleep(0.5)
        return Resposta.ESTA_VEZ

    s = Seguranca(perguntar=demora, pastas_conhecidas=[])
    alvo = pasta(tmp_path, "projeto")
    ex = asyncio.run(Acoes().executar("abrir_pasta", {}, lambda: abrir(s, alvo)[0].texto, 0.1))
    assert ex.texto.startswith("Abri") and not ex.cancelada and not ex.atrasada


@pytest.mark.parametrize("resposta, estado", [(Resposta.NEGAR, "cancelada"), (Resposta.SESSAO, "concluida")])
def test_historico_diz_o_que_foi_pedido_e_decidido(tmp_path, resposta, estado):
    s, _ = seguranca(tmp_path, resposta)
    alvo = pasta(tmp_path, "projeto")
    abrir(s, alvo)
    fim = s.historico()[-1]
    assert (fim["estado"], fim["decisao"], fim["permissao"], fim["pasta"]) == (
        estado, resposta.value, "ler_arquivos", os.path.realpath(alvo))

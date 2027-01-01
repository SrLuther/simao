"""Etapa 2B.2: a janela de tarefas e o nível de autonomia na Central (janelas fora da tela)."""
import threading

from simao.nucleo import Resultado
from simao.nucleo import catalogo_padrao
from simao.nucleo.seguranca import Estado, Nivel, Pedido, Resposta, Seguranca
from simao.ui.permissoes import DialogoAutorizacao, DialogoPermissoes
from simao.ui.tarefas import DialogoTarefas
from tests.test_autonomia import feito, ferramentas, gerente, interrompida, passos, politica


def montar(tmp_path, nivel=Nivel.AUTONOMO):
    s, _ = politica(tmp_path, nivel)
    registro = []
    g = gerente(tmp_path, s, ferramentas(a=(feito(registro, "a"), {}), b=(feito(registro, "b"), {})))
    return s, g, registro


def test_sem_tarefas_os_botoes_ficam_apagados(app, tmp_path):
    janela = DialogoTarefas(montar(tmp_path)[1])
    assert janela.lista.count() == 0
    assert not any(b.isEnabled() for b in janela.botoes.values())


def test_botao_desligado_tem_outra_cara(app, tmp_path):
    assert "QPushButton:disabled" in DialogoTarefas(montar(tmp_path)[1]).styleSheet()


def test_mostra_o_plano_e_o_que_da_para_fazer(app, tmp_path):
    _, g, registro = montar(tmp_path)
    g.criar("fazer a", passos("a"))
    janela = DialogoTarefas(g)
    assert "fazer a" in janela.lista.item(0).text() and "preciso de a" in janela.detalhe.toPlainText()
    assert janela.botoes["continuar"].isEnabled() and janela.botoes["cancelar"].isEnabled()
    janela.botoes["continuar"].click()
    g.aguardar(5)
    janela.atualizar()
    assert registro == ["a"] and "concluída" in janela.lista.item(0).text()
    assert not janela.botoes["cancelar"].isEnabled() and janela.botoes["rotina"].isEnabled()


def test_cancelar_pela_tela(app, tmp_path):
    _, g, registro = montar(tmp_path)
    ident = g.criar("a", passos("a")).id
    janela = DialogoTarefas(g)
    janela.botoes["cancelar"].click()
    assert g.obter(ident).situacao.value == "cancelada" and registro == []
    assert "cancelada" in janela.aviso.text().lower()


def test_dono_resolve_o_passo_indeterminado_pela_tela(app, tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    g = interrompida(tmp_path, s, ferramentas(a=(feito([], "a"), {}), b=(feito([], "b"), {})))
    janela = DialogoTarefas(g)
    assert janela.botoes["feito"].isEnabled() and janela.botoes["refazer"].isEnabled()
    janela.botoes["feito"].click()
    assert g.listar()[0].passos[0].estado == Estado.CONCLUIDA and not janela.botoes["feito"].isEnabled()


def test_nivel_de_autonomia_na_central(app, tmp_path):
    s = Seguranca(tmp_path / "permissoes.json")
    janela = DialogoPermissoes(s, catalogo_padrao())
    assert janela.nivel.count() == 5 and janela.nivel.currentData() == 3
    janela.nivel.setCurrentIndex(0)
    assert s.nivel == Nivel.CONSULTIVO
    s.restaurar()
    janela._atualizar()
    assert janela.nivel.currentData() == 3


def test_aprovar_plano_tem_botoes_proprios(app):
    pedido = Pedido("", "Aprovar o plano da tarefa", "tarefa", "x", "", "1. a", "R1", "r",
                    (Resposta.ESTA_VEZ, Resposta.NEGAR))
    janela = DialogoAutorizacao(pedido)
    assert [b.text() for b in janela.botoes.values()] == ["Aprovar o plano", "Recusar"]


def janela_usada(app, g):
    """Aberta, com várias tarefas antigas e a mais antiga escolhida por quem está olhando."""
    for n in range(8):
        g.criar(f"antiga {n}", passos("a"))
    janela = DialogoTarefas(g)
    janela.show()
    janela.lista.setCurrentRow(7)
    app.processEvents()
    return janela


def visivel(janela, linha):
    caixa = janela.lista.visualItemRect(janela.lista.item(linha))
    return caixa.top() >= 0 and caixa.bottom() <= janela.lista.viewport().height()


def test_tarefa_nova_e_escolhida_e_aparece_na_janela_ja_usada(app, tmp_path):
    g = montar(tmp_path)[1]
    janela = janela_usada(app, g)
    g.criar("nova", passos("a"))
    janela.atualizar()
    app.processEvents()
    assert janela.lista.currentRow() == 0 and visivel(janela, 0)
    assert "nova" in janela.detalhe.toPlainText() and janela.botoes["cancelar"].isEnabled()


def test_tarefa_antiga_que_volta_a_rodar_e_escolhida(app, tmp_path):
    s, _ = politica(tmp_path, Nivel.AUTONOMO)
    solta = threading.Event()
    g = gerente(tmp_path, s, ferramentas(a=(lambda c, a: solta.wait(5) and Resultado("ok"), {})))
    primeira = g.criar("a que volta", passos("a")).id
    g.criar("outra", passos("a"))
    janela = DialogoTarefas(g)
    assert "outra" in janela.detalhe.toPlainText()
    try:
        assert g.iniciar(primeira)
        janela.atualizar()
        assert "a que volta" in janela.detalhe.toPlainText() and janela.botoes["pausar"].isEnabled()
    finally:
        solta.set()
        g.aguardar(5)


def test_escolha_de_quem_olha_nao_e_desfeita_na_atualizacao(app, tmp_path):
    g = montar(tmp_path)[1]
    janela = janela_usada(app, g)
    janela.atualizar()
    janela.atualizar()
    assert janela.lista.currentRow() == 7


def test_mostra_o_identificador_da_tarefa(app, tmp_path):
    _, g, _ = montar(tmp_path)
    ident = g.criar("fazer a", passos("a")).id
    assert f"Identificador: {ident}" in DialogoTarefas(g).detalhe.toPlainText()

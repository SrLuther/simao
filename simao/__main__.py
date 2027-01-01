import logging
import sys
import time
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QStandardPaths, QTimer, QTranslator
from PySide6.QtWidgets import QApplication

from . import __version__, instancia, registro, tempo, windows
from .agenda import Agenda
from .configuracao import carregar, homologacao, pasta_dados, preparar_homologacao, salvar
from .conversa import Conversa
from .google_agenda import GoogleAgenda
from .ia import ClienteIA
from .motores.estado import Estado
from .visual.preferencias import Visual
from .memoria import Memoria
from .nucleo import PADRAO
from .nucleo.seguranca import Seguranca
from .nucleo.tarefas import Gerente
from .ui.janela import JanelaPrincipal
from .ui.navegador import Navegador, PonteNavegador
from .ui.overlay import Controlador
from .tradutor import traduzir
from .ui.permissoes import PonteAutorizacao
from .voz.controle import ControleVoz
from .voz.escuta import Escuta
from .voz.fala import VozSaida
from .voz.natural import VozNatural
from .voz.transcricao import TranscritorGoogle, palavras
from .voz.vivo import ConversaViva, Ferramentas


def criar_atalho():
    area = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
    windows.criar_atalho(sys.executable, Path(area))


def mexe_no_windows() -> bool:
    """Só o .exe em uso mexe no início automático e no atalho; o de homologação, nunca."""
    return bool(getattr(sys, "frozen", False)) and not homologacao()


def tentar(acao, o_que: str, avisar) -> bool:
    """Falha do Windows (pasta protegida, política) vira aviso, não impede de abrir."""
    try:
        acao()
        return True
    except OSError:
        avisar(f"O Windows não deixou configurar {o_que}. O resto funciona normalmente.")
        return False


def main():
    app = QApplication(sys.argv)
    tradutor = QTranslator(app)  # botões e menus do Qt em português do Brasil
    if tradutor.load("qtbase_pt_BR", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(tradutor)
    # antes de tocar em qualquer arquivo: só uma cópia mexe neles
    canal = instancia.NOME
    if homologacao():
        canal += "-homologacao"
        app.setApplicationName("Simao-homologacao")  # perfil do navegador separado
    trava = instancia.adquirir(canal)
    if trava is None:
        instancia.chamar(canal)
        sys.exit(0)
    preparar_homologacao()
    registro.iniciar(pasta_dados())
    logging.getLogger("simao").info("Simão %s iniciado", __version__)
    config = carregar()
    registro.esconder(config.chave_nvidia, config.chave_gemini)
    memoria = Memoria(pasta_dados())
    arquivo_visual = pasta_dados() / "visual.json"
    if not arquivo_visual.exists():  # primeira abertura com a identidade nova
        config.tema = "pantera"
        salvar(config)
        Visual().salvar(arquivo_visual)
    janela = JanelaPrincipal(None, config, memoria)
    janela.ligar_visual(arquivo_visual)
    navegador = Navegador()
    janela.por_navegador(navegador)
    ponte = PonteNavegador(navegador, mostrar=janela.mostrar_navegador)
    agenda = Agenda(pasta_dados(), google=GoogleAgenda(pasta_dados()))
    autorizacao = PonteAutorizacao(janela)
    seguranca = Seguranca(pasta_dados() / "permissoes.json", perguntar=autorizacao.perguntar)
    ia = ClienteIA(config, estado=Estado(pasta_dados() / "motores.json"), avisar=janela.trocou.emit)
    janela.por_autorizacao(autorizacao)
    janela.conversa = Conversa(config, ia, memoria, ponte, agenda=agenda, seguranca=seguranca)
    janela.conversa.avisar = janela.recado.emit
    janela.conversa.tarefas = Gerente(pasta_dados() / "tarefas.json", PADRAO, lambda: janela.conversa, seguranca)

    def lista():
        return palavras(config, janela.cidade_detectada)

    saida = VozNatural(config, VozSaida(config.voz))
    controle = ControleVoz(saida, Escuta(
        lista=lista, envolver=lambda local: TranscritorGoogle(config, local, lista)))
    janela.por_voz(controle)
    janela.por_remoto(janela.conversa.remoto)
    viva = ConversaViva(config, Ferramentas(janela.conversa))
    viva.lista = lista

    def pode_ouvir():
        return seguranca.permitido("microfone")

    controle.escuta.permitido = viva.permitido = pode_ouvir
    janela.por_conversa_viva(viva)
    janela.por_agenda(agenda)
    janela.por_tarefas(janela.conversa.tarefas)
    windows.registrar_tecla_global(app, janela._apertou_falar)
    janela.overlay = Controlador(pasta_dados() / "overlay.json", seguranca, parent=janela)
    janela.overlay.ligar_atalhos(windows.Atalhos(app))
    janela.overlay.ligar_tradutor(
        lambda texto, destino, origem="", glossario="": traduzir(ia, texto, destino, origem, glossario))

    def microfone_ocupado() -> str:
        if viva.ativa:
            return "Encerre a conversa ao vivo para usar o microfone aqui."
        return "O Simão está silenciado: tire o silêncio para falar." if janela.mudo else ""

    janela.overlay.ligar_voz(falar=controle.falar, calar=saida.parar, ditar=controle.escuta.ditar,
                             calar_microfone=controle.escuta.cancelar, ocupado=microfone_ocupado)
    controle.escuta.estado.connect(janela.overlay.estado_do_microfone)
    app.aboutToQuit.connect(janela.overlay.esconder)

    def despedida():
        janela.estados.evento("desligando", 5, time.monotonic())
        janela.atualizar_visual()
        janela.tocar_som("fim")
        time.sleep(0.3)  # o som curto termina antes de o processo sair

    app.aboutToQuit.connect(despedida)

    instalado = mexe_no_windows()
    if homologacao():
        janela.setWindowTitle("Simão (homologação)")

    def aplicar_opcoes():
        saida.usar(config.voz)
        controle.escuta.ligar_chamado(config.chamado_ligado and not viva.ativa and not janela.mudo)
        if instalado:
            tentar(lambda: windows.iniciar_com_windows(config.iniciar_com_windows, sys.executable),
                   "o início automático", janela._avisar)

    def aplicar_permissoes():
        if not pode_ouvir():  # revogado: fecha o microfone agora
            viva.parar()
            controle.escuta.cancelar()
        controle.escuta.ligar_chamado(config.chamado_ligado and pode_ouvir() and not viva.ativa
                                      and not janela.mudo)

    autorizacao.mudou.connect(aplicar_permissoes)  # a mudança pode vir de outra thread
    seguranca.observar_mudanca(autorizacao.mudou.emit)
    janela.configurou.connect(aplicar_opcoes)
    janela.configurou.connect(lambda: registro.esconder(config.chave_nvidia, config.chave_gemini))

    def atualizar_tempo():
        janela.atualizar_previsao(tempo.previsao)

    janela.configurou.connect(atualizar_tempo)
    relogio_do_tempo = QTimer(janela)
    relogio_do_tempo.timeout.connect(atualizar_tempo)
    relogio_do_tempo.start(60 * 60 * 1000)
    atualizar_tempo()
    aplicar_opcoes()
    if instalado:
        def atalho():
            return tentar(criar_atalho, "o atalho", janela._avisar)

        janela.criar_atalho = lambda: atalho() and janela._avisar("Atalho criado na área de trabalho!")
        if not config.atalho_criado and atalho():
            config.atalho_criado = True
            salvar(config)
    janela.show()
    janela.tocar_som("inicio")
    app.servidor_instancia = instancia.atender(canal, janela.aparecer)
    if not saida.disponivel:
        janela._avisar("Não achei uma voz em português do Brasil no Windows. Vou responder só por escrito.")
    if not ia.configurados():
        QTimer.singleShot(0, janela.abrir_configuracoes)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

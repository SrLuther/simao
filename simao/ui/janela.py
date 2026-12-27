"""Janela principal."""
import sys
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..conversa import Fala
from ..ia import PROVEDORES
from .agenda import PainelAgenda
from .aro import CORES_ARO, Aro
from .configuracoes import DialogoConfiguracoes
from .historico import Historico
from .remoto import AcessoRemoto
from .tema import cores, estilo

_DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
         "sábado", "domingo"]


TEXTOS_ESTADO = {"ouvindo": "Ouvindo você", "falando": "Falando", "pensando": "Pensando...",
                 "repouso": 'Em repouso: diga "Simão"', "botao": "Aperte Falar",
                 "mudo": "Microfone desligado"}


def pasta_recursos() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parents[2])) / "assets"


def saudacao_relogio(agora: datetime) -> str:
    return f"{_DIAS[agora.weekday()]}, {agora:%d/%m/%Y · %H:%M}"


class JanelaPrincipal(QMainWindow):
    respondeu = Signal(object)
    abrir_link = Signal(str)
    configurou = Signal()
    recado = Signal(str)
    chegou_previsao = Signal(object)
    sincronizou = Signal(str)

    def __init__(self, conversa, config, memoria):
        super().__init__()
        self.conversa, self.config, self.memoria = conversa, config, memoria
        self.setWindowTitle("Simão")
        self.setWindowIcon(QIcon(str(pasta_recursos() / "gato.ico")))
        self.resize(1400, 820)

        self.aro = Aro(QPixmap(str(pasta_recursos() / "gato.png")))
        self.situacao_texto = QLabel()
        self.situacao_texto.setWordWrap(True)
        self.situacao_texto.setFixedWidth(178)
        self.situacao_texto.setAlignment(Qt.AlignCenter)
        nome = QLabel("Simão")
        nome.setObjectName("nome")
        self.estado = QLabel("pronto")
        self.provedor = QLabel()
        self.hora = QLabel()
        self.hora.setObjectName("hora")
        self.relogio = QLabel()
        for rotulo in (self.estado, self.provedor, self.relogio):
            rotulo.setObjectName("suave")
            rotulo.setWordWrap(True)
            rotulo.setFixedWidth(178)
            rotulo.setAlignment(Qt.AlignCenter)

        lateral = QFrame()
        lateral.setObjectName("lateral")
        lateral.setFixedWidth(210)
        self.topo = QVBoxLayout(lateral)
        self.topo.setContentsMargins(16, 24, 16, 20)
        for widget in (self.aro, nome, self.situacao_texto, self.estado, self.provedor):
            self.topo.addWidget(widget, 0, Qt.AlignHCenter)
        self.tempo = QLabel()
        self.tempo.setObjectName("suave")
        self.tempo.setWordWrap(True)
        self.tempo.setAlignment(Qt.AlignCenter)
        self.topo.addSpacing(12)
        self.topo.addWidget(self.tempo)
        self.topo.addStretch(1)
        self.topo.addWidget(self.hora, 0, Qt.AlignHCenter)
        self.topo.addWidget(self.relogio, 0, Qt.AlignHCenter)
        self.topo.addSpacing(16)
        self.alternar_navegador = QPushButton("Esconder painel")
        self.alternar_navegador.hide()
        self.alternar_navegador.clicked.connect(
            lambda: self.mostrar_painel(self.painel.isHidden()))
        engrenagem = QPushButton("Configurações")
        engrenagem.clicked.connect(self.abrir_configuracoes)
        self.botao_silenciar = QPushButton("🔇 Silenciar")
        self.botao_silenciar.setToolTip("Fecha o microfone até você ligar de novo")
        self.botao_silenciar.clicked.connect(lambda: self.silenciar(not self.mudo))
        self.topo.addWidget(self.botao_silenciar)
        self.topo.addWidget(self.alternar_navegador)
        self.topo.addWidget(engrenagem)

        self.historico = Historico()
        self.historico.anchorClicked.connect(lambda url: self.abrir_link.emit(url.toString()))

        atalhos = QHBoxLayout()
        self.atalho_noticias = QPushButton("Notícias de hoje")
        self.atalho_noticias.clicked.connect(lambda: self.enviar("Quais as notícias de hoje?"))
        self.atalho_resumir = QPushButton("Resumir esta página")
        self.atalho_resumir.clicked.connect(lambda: self.enviar("Resuma esta página"))
        self.atalho_pesquisar = QPushButton("Pesquisar")
        self.atalho_pesquisar.clicked.connect(self._pesquisar)
        for botao in (self.atalho_noticias, self.atalho_resumir, self.atalho_pesquisar):
            atalhos.addWidget(botao)
        atalhos.addStretch(1)

        self.campo = QLineEdit()
        self.campo.setObjectName("campo")
        self.campo.setPlaceholderText("Escreva para o Simão...")
        self.campo.returnPressed.connect(self._enviar_campo)
        self.botao_enviar = QPushButton("Enviar")
        self.botao_enviar.setObjectName("principal")
        self.botao_enviar.clicked.connect(self._enviar_campo)
        self.linha = QHBoxLayout()
        self.linha.addWidget(self.campo, 1)
        self.linha.addWidget(self.botao_enviar)

        conversa_coluna = QVBoxLayout()
        conversa_coluna.setContentsMargins(16, 16, 16, 16)
        conversa_coluna.addWidget(self.historico, 1)
        conversa_coluna.addLayout(atalhos)
        conversa_coluna.addLayout(self.linha)

        esquerda = QWidget()
        lado_a_lado = QHBoxLayout(esquerda)
        lado_a_lado.setContentsMargins(0, 0, 0, 0)
        lado_a_lado.setSpacing(0)
        lado_a_lado.addWidget(lateral)
        lado_a_lado.addLayout(conversa_coluna, 1)

        self.painel_direito = QSplitter()
        self.painel_direito.addWidget(esquerda)
        self.setCentralWidget(self.painel_direito)
        self.aplicar_tema()

        self.chegou_previsao.connect(self.mostrar_previsao)
        self.navegador = None
        self.painel = None
        self.painel_agenda = None
        self.voz = None
        self.viva = None
        self.agenda = None
        self.remoto = None
        self.cidade_detectada = ""
        self.mudo = False
        self.criar_atalho = None
        self.respondeu.connect(self._mostrar_fala)
        self.recado.connect(self._mostrar_recado)
        self.ocupado = False
        self._pendente = ""
        timer = QTimer(self)
        timer.timeout.connect(self._tique)
        timer.start(1000)
        self._tique()
        self._situacao = ""
        aro = QTimer(self)
        aro.timeout.connect(self.atualizar_aro)
        aro.start(100)
        self.atualizar_aro()

    def aparecer(self):
        """Alguém abriu o Simão de novo: mostra esta janela."""
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def por_navegador(self, navegador):
        self.navegador = navegador
        self._por_vista("Navegador", navegador)
        self.abrir_link.connect(self._abrir_no_navegador)

    def _por_vista(self, nome: str, tela: QWidget):
        """O lado direito alterna entre telas, com um botão para cada uma."""
        if not self.painel:
            self.painel = QWidget()
            self.vistas = QStackedWidget()
            self._abas = QHBoxLayout()
            self._abas.addStretch(1)
            coluna = QVBoxLayout(self.painel)
            coluna.setContentsMargins(8, 8, 8, 8)
            coluna.addLayout(self._abas)
            coluna.addWidget(self.vistas, 1)
            self.painel_direito.addWidget(self.painel)
            self.painel_direito.setSizes([740, 660])
            self.alternar_navegador.show()
        botao = QPushButton(nome)
        botao.setCheckable(True)
        botao.setAutoExclusive(True)
        botao.clicked.connect(lambda: self.vistas.setCurrentWidget(tela))
        self.vistas.addWidget(tela)
        self.vistas.currentChanged.connect(lambda: botao.setChecked(self.vistas.currentWidget() is tela))
        botao.setChecked(self.vistas.currentWidget() is tela)
        self._abas.insertWidget(self._abas.count() - 1, botao)

    def por_voz(self, controle):
        self.voz = controle
        self.botao_falar = QPushButton("🎤 Falar")
        self.botao_falar.setObjectName("principal")
        self.botao_falar.setToolTip("Falar com o Simão (Ctrl+Alt+S). Também interrompe a fala dele.")
        self.botao_falar.clicked.connect(self._apertou_falar)
        self.linha.addWidget(self.botao_falar)
        controle.pedido.connect(self.enviar)
        controle.estado.connect(self._mostrar_estado)
        controle.erro.connect(self._avisar)

    def silenciar(self, mudo: bool):
        self.mudo = mudo
        self.botao_silenciar.setText("🎙 Reativar microfone" if mudo else "🔇 Silenciar")
        if self.viva:
            self.viva.mudo = mudo
        if self.voz:
            if mudo:
                self.voz.escuta.cancelar()
            livre = not mudo and not (self.viva and self.viva.ativa)
            self.voz.escuta.ligar_chamado(livre and self.config.chamado_ligado)
        self.estado.setText("microfone desligado" if mudo else "pronto")

    def por_remoto(self, remoto):
        self.remoto = remoto
        self.acesso = AcessoRemoto(self, remoto)
        self.topo.insertWidget(self.topo.indexOf(self.tempo), self.acesso.aviso, 0, Qt.AlignHCenter)

    def por_conversa_viva(self, viva):
        self.viva = viva
        self.botao_conversar = QPushButton("💬 Conversar")
        self.botao_conversar.setObjectName("principal")
        self.botao_conversar.setToolTip("Conversa ao vivo. O áudio do microfone vai para o Google.")
        self.botao_conversar.clicked.connect(self.alternar_conversa)
        self.linha.addWidget(self.botao_conversar)

        def nome():
            return self.config.nome_usuario or "Você"

        viva.ouviu.connect(lambda t: self.historico.acrescentar(nome(), t, do_usuario=True))
        viva.falou.connect(lambda t, links: self.historico.acrescentar("Simão", t, links))
        viva.estado.connect(self.estado.setText)
        viva.erro.connect(self._avisar)
        viva.atrasada.connect(lambda t: self.historico.acrescentar("Simão", t))
        viva.encerrou.connect(self._conversa_acabou)

    def por_agenda(self, agenda):
        self.agenda = agenda
        self._lembretes: list[str] = []  # escritos, esperando a hora de falar
        self._sincronia, self._primeira, self._problema = None, True, ""
        botao = QPushButton("Agenda")
        botao.clicked.connect(self.mostrar_agenda)
        self.topo.insertWidget(self.topo.indexOf(self.botao_silenciar), botao)
        self.painel_agenda = PainelAgenda(agenda)
        self._por_vista("Agenda", self.painel_agenda)
        self.sincronizou.connect(self._sincronizou)
        for intervalo, acao in ((1000, self.ver_agenda), (5 * 60 * 1000, self.sincronizar_agenda)):
            relogio = QTimer(self)
            relogio.timeout.connect(acao)
            relogio.start(intervalo)
        self.sincronizar_agenda()

    def sincronizar_agenda(self):
        """Fala com o Google fora da tela; sem Google ligado, não faz nada."""
        if not self.agenda.google_ligado:
            self._primeira = False
        elif not (self._sincronia and self._sincronia.is_alive()):
            self._sincronia = threading.Thread(
                target=lambda: self.sincronizou.emit(self.agenda.sincronizar()), daemon=True)
            self._sincronia.start()

    def _sincronizou(self, problema: str):
        self._primeira = False
        if problema and problema != self._problema:
            self.historico.acrescentar("Simão", problema)
        self._problema = problema

    def ver_agenda(self):
        """Escreve o que venceu na hora; fala quando não for atropelar ninguém."""
        if self._primeira and self._sincronia and self._sincronia.is_alive():
            return  # o que foi apagado no Google com o aplicativo fechado não deve tocar
        self.painel_agenda.atualizar()
        for compromisso in self.agenda.vencidos():
            self._lembretes.append(self.agenda.lembrete(compromisso))
            self.historico.acrescentar("Simão", self._lembretes[-1])
        if not self.voz:
            self._lembretes.clear()
        elif self._lembretes and self._livre_para_falar():
            self.voz.falar(" ".join(self._lembretes))
            self._lembretes.clear()

    def _livre_para_falar(self) -> bool:
        saida, escuta = getattr(self.voz, "saida", None), getattr(self.voz, "escuta", None)
        return not (self.ocupado or (self.viva and self.viva.ativa)
                    or any(getattr(saida, a, False) for a in ("falando", "preparando"))
                    or any(getattr(escuta, a, False) for a in ("ouvindo", "pensando", "ouvindo_botao")))

    def alternar_conversa(self):
        if self.viva.ativa:
            self.viva.parar()
            return
        if self.voz:  # só um dono do microfone e do som por vez
            self.voz.saida.parar()
            self.voz.escuta.ligar_chamado(False)
        self.viva.iniciar()
        if self.viva.ativa:
            self.botao_conversar.setText("⏹ Encerrar conversa")
            if self.voz:
                self.botao_falar.setText("✋ Interromper")
        else:
            self._conversa_acabou()

    def _conversa_acabou(self):
        self.botao_conversar.setText("💬 Conversar")
        if self.voz:
            self.botao_falar.setText("🎤 Falar")
            self.voz.escuta.ligar_chamado(self.config.chamado_ligado and not self.mudo)

    def _apertou_falar(self):
        if self.viva and self.viva.ativa:
            self.viva.interromper()
        else:
            if self.mudo:
                self.silenciar(False)
            self.voz.apertar_botao()

    def _mostrar_estado(self, texto: str):
        if self.viva and self.viva.ativa:
            return
        if not (self.ocupado and texto == "pronto"):
            self.estado.setText(texto)

    def _avisar(self, texto: str):
        self.estado.setText("pronto")
        self.historico.acrescentar("Simão", texto)

    def mostrar_painel(self, visivel: bool = True):
        self.painel.setVisible(visivel)
        self.alternar_navegador.setText("Esconder painel" if visivel else "Mostrar painel")

    def mostrar_navegador(self):
        self.vistas.setCurrentWidget(self.navegador)
        self.mostrar_painel()

    def mostrar_agenda(self):
        self.painel_agenda.atualizar()
        self.vistas.setCurrentWidget(self.painel_agenda)
        self.mostrar_painel()

    def _abrir_no_navegador(self, url: str):
        self.mostrar_navegador()
        self.navegador.abrir(url)

    def situacao(self) -> str:
        """O que o Simão está fazendo, para a cor do aro."""
        if self.viva and self.viva.ativa:
            if self.mudo and not (self.viva.alto.tocando or self.viva.pensando):
                return "mudo"
            return "falando" if self.viva.alto.tocando else "pensando" if self.viva.pensando else "ouvindo"
        saida = getattr(self.voz, "saida", None)
        escuta = getattr(self.voz, "escuta", None)
        if getattr(saida, "falando", False):
            return "falando"
        if getattr(escuta, "ouvindo", False):
            return "ouvindo"
        if self.ocupado or getattr(escuta, "pensando", False) or getattr(saida, "preparando", False):
            return "pensando"
        if self.mudo:
            return "mudo"
        return "repouso" if self.config.chamado_ligado else "botao"

    def atualizar_aro(self):
        situacao = self.situacao()
        viva = self.viva and self.viva.ativa
        fonte = self.viva if viva else getattr(self.voz, "escuta", None)
        self.aro.definir(situacao, getattr(fonte, "nivel", 0.0))
        if situacao != self._situacao:
            self._situacao = situacao
            self.situacao_texto.setText(TEXTOS_ESTADO[situacao])
            self.situacao_texto.setStyleSheet(
                f"font-size: 16px; font-weight: 600; color: {CORES_ARO[situacao]};")

    def _tique(self):
        data, hora = saudacao_relogio(datetime.now()).split(" · ")
        self.hora.setText(hora)
        self.relogio.setText(data.replace(", ", "\n"))

    def atualizar_previsao(self, buscar):
        def tarefa():
            try:
                self.chegou_previsao.emit(buscar(self.config.cidade))
            except Exception:  # noqa: BLE001 - qualquer falha vira "previsão indisponível"
                self.chegou_previsao.emit(None)

        threading.Thread(target=tarefa, daemon=True).start()

    def mostrar_previsao(self, p):
        if p is not None:
            self.cidade_detectada = p.cidade
        self.tempo.setText("previsão indisponível" if p is None else
                           f"{p.cidade}\n{p.agora}° agora · {p.descricao}\n"
                           f"máx. {p.maxima}° · mín. {p.minima}°\nchuva {p.chuva}%")

    def aplicar_tema(self):
        self.setStyleSheet(estilo(self.config.tema))
        self.historico.cor_link = cores(self.config.tema)["link"]

    def _pesquisar(self):
        if self.navegador:
            self.mostrar_navegador()
            self.navegador.endereco.setFocus()

    def _enviar_campo(self):
        texto = self.campo.text().strip()
        if texto and not self.ocupado:
            self.campo.clear()
            self.enviar(texto)

    def enviar(self, texto: str):
        if self.ocupado:
            self._pendente = texto  # falado enquanto ele pensava
            return
        self.ocupado = True
        self.botao_enviar.setEnabled(False)
        self.estado.setText("Pensando...")
        self.historico.acrescentar(self.config.nome_usuario or "Você", texto, do_usuario=True)
        threading.Thread(target=lambda: self.respondeu.emit(self.conversa.responder(texto)),
                         daemon=True).start()

    def _mostrar_recado(self, texto: str):
        self.historico.acrescentar("Simão", texto)
        if self.voz:
            self.voz.falar(texto)

    def _mostrar_fala(self, fala: Fala):
        self.historico.acrescentar("Simão", fala.texto, fala.links)
        if self.voz and not (self.viva and self.viva.ativa):
            self.voz.falar(fala.texto)
        if fala.provedor:
            self.provedor.setText(f"Usando: {PROVEDORES[fala.provedor]['nome']}")
        self.estado.setText("pronto")
        self.botao_enviar.setEnabled(True)
        self.ocupado = False
        if self._pendente:
            texto, self._pendente = self._pendente, ""
            self.enviar(texto)

    def abrir_configuracoes(self):
        vozes = self.voz.saida.nomes() if self.voz else ()
        if DialogoConfiguracoes(self.config, self.memoria, self, vozes=vozes,
                                atalho=self.criar_atalho, agenda=self.agenda, remoto=self.remoto).exec():
            self.aplicar_tema()
            self.configurou.emit()

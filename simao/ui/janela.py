"""Janela principal."""
import logging
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import anexos, cancelamento, registro
from ..conversa import Fala
from ..ia import PROVEDORES
from ..nucleo import PADRAO
from ..nucleo.seguranca import Modo
from ..visual import sons
from ..visual.estados import ESTADOS, Estados
from ..visual.pantera import Pantera
from ..visual.preferencias import Visual
from .agenda import PainelAgenda
from .aparencia import DialogoAparencia
from .configuracoes import DialogoConfiguracoes
from .desempenho import DialogoDesempenho
from .historico import Historico
from .modos import Compacto, Imersivo
from .motores import DialogoMotores
from .overlay_config import DialogoOverlay
from .permissoes import DialogoPermissoes
from .remoto import AcessoRemoto
from .tarefas import DialogoTarefas
from .tema import cores, estilo

_DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
         "sábado", "domingo"]


FALHA = "Ops, algo quebrou enquanto eu respondia, e não sei se o pedido foi concluído. Confira antes de repetir."
AINDA_PENSANDO = "Ainda estou trabalhando nisso, só mais um pouco."
LIMITE = ("Passou do meu limite de espera e não tenho a resposta. Pedi o cancelamento, mas a consulta em andamento "
          "ainda pode estar rodando; aviso aqui quando ela parar.")
CANCELADO = "O pedido que passou do limite foi cancelado sem concluir."
ATRASADA = "Sobre o pedido que passou do limite:"
log = logging.getLogger(__name__)

_OLED_PARADO_S = 120


def pasta_recursos() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parents[2])) / "assets"


def saudacao_relogio(agora: datetime) -> str:
    return f"{_DIAS[agora.weekday()]}, {agora:%d/%m/%Y · %H:%M}"


class JanelaPrincipal(QMainWindow):
    respondeu = Signal(object)
    abrir_link = Signal(str)
    configurou = Signal()
    recado = Signal(str)
    trocou = Signal(str)  # o motor de IA mudou; chega da thread que perguntou
    chegou_previsao = Signal(object)
    anexou = Signal(object)
    nao_anexou = Signal(str)
    sincronizou = Signal(str)
    demora_ms, limite_ms = 60_000, 180_000  # pedido por texto: aviso de demora e desistência

    def __init__(self, conversa, config, memoria):
        super().__init__()
        self.conversa, self.config, self.memoria = conversa, config, memoria
        self.setWindowTitle("Simão")
        self.setWindowIcon(QIcon(str(pasta_recursos() / "gato.ico")))
        self.resize(1400, 820)

        self.visual, self.arquivo_visual = Visual(), None  # quem abre o programa liga o arquivo
        self.estados = Estados()
        self.tocador = sons.Tocador()
        self.autorizacao = self.tarefas = None
        self.compacto = self.imersivo = None
        self._rodava, self._parado_desde = "", time.monotonic()
        self.pantera = Pantera(self.visual)
        self.pantera.setFixedSize(178, 192)
        self.microfone = QLabel()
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
        for rotulo in (self.estado, self.provedor, self.relogio, self.microfone):
            rotulo.setObjectName("suave")
            rotulo.setWordWrap(True)
            rotulo.setFixedWidth(178)
            rotulo.setAlignment(Qt.AlignCenter)

        lateral = QFrame()
        lateral.setObjectName("lateral")
        lateral.setFixedWidth(210)
        self.topo = QVBoxLayout(lateral)
        self.topo.setContentsMargins(16, 24, 16, 20)
        for widget in (self.pantera, nome, self.situacao_texto, self.microfone, self.estado, self.provedor):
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
        self.botao_central = QPushButton("Central")
        self.botao_central.setMenu(self._menu_central())
        self.topo.addWidget(self.botao_central)
        modos = QHBoxLayout()
        self.botao_compacto, self.botao_imersivo = QPushButton("Compacto"), QPushButton("Imersivo")
        for botao, acao in ((self.botao_compacto, self.compactar), (self.botao_imersivo, self.imergir)):
            botao.setStyleSheet("padding: 7px 2px;")  # dois lado a lado na coluna estreita
            botao.clicked.connect(lambda _=False, a=acao: a())
            modos.addWidget(botao)
        self.topo.addLayout(modos)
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
        escrita = QHBoxLayout()
        self.anexo = None
        self.etiqueta_anexo = QPushButton()
        self.etiqueta_anexo.clicked.connect(lambda _=False: self._tirar_anexo())
        self.etiqueta_anexo.hide()
        self.detalhado = QCheckBox("Resposta detalhada")
        self.detalhado.setToolTip("Texto completo, com código, para ler na tela. A voz não lê tudo.")
        self.botao_anexar = QPushButton("Anexar")
        self.botao_anexar.setToolTip("Perguntar sobre um arquivo ou uma imagem")
        self.botao_anexar.clicked.connect(lambda _=False: self.escolher_anexo())
        self.botao_imagem = QPushButton("Criar imagem")
        self.botao_imagem.setToolTip("Gera uma imagem do que está escrito, pela Cloudflare gratuita")
        self.botao_imagem.clicked.connect(lambda _=False: self._criar_imagem())
        for widget in (self.etiqueta_anexo, self.detalhado, self.botao_anexar, self.botao_imagem):
            escrita.addWidget(widget)
        escrita.addStretch(1)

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
        conversa_coluna.addLayout(escrita)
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
        self.anexou.connect(self._anexar)
        self.nao_anexou.connect(self._nao_anexou)
        self.recado.connect(self._mostrar_recado)
        self.trocou.connect(self.trocou_de_provedor)
        self.ocupado = False
        self._pendente = ""
        self._numero = self._atual = 0
        self._cancelar = threading.Event()
        timer = QTimer(self)
        timer.timeout.connect(self._tique)
        timer.start(1000)
        self._tique()
        visual = QTimer(self)
        visual.timeout.connect(self.atualizar_visual)
        visual.start(100)
        self.atualizar_visual()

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

    def por_autorizacao(self, ponte):
        self.autorizacao = ponte

    def por_tarefas(self, gerente):
        self.tarefas, self.janela_tarefas = gerente, None
        self._rodava = ""
        gerente.avisar = self.recado.emit  # chega da thread da tarefa
        self.botao_tarefas = QPushButton("Tarefas")
        self.botao_tarefas.clicked.connect(self.mostrar_tarefas)
        self.topo.insertWidget(self.topo.indexOf(self.botao_silenciar), self.botao_tarefas)
        relogio = QTimer(self)
        relogio.timeout.connect(lambda: gerente.rodar_rotinas())
        relogio.start(30_000)

    def mostrar_tarefas(self):
        if self.janela_tarefas is None:
            self.janela_tarefas = DialogoTarefas(self.tarefas, self)
        self.janela_tarefas.atualizar()
        self.janela_tarefas.show()
        self.janela_tarefas.raise_()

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
            self.tocar_som("notificacao")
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
        self.estados.evento("falha", 4, time.monotonic())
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

    def _fatos(self) -> dict:
        """O que o programa está fazendo agora, lido das próprias peças."""
        saida, escuta = getattr(self.voz, "saida", None), getattr(self.voz, "escuta", None)
        viva = self.viva if self.viva and self.viva.ativa else None
        ia = getattr(self.conversa, "ia", None)
        falando = bool(getattr(saida, "falando", False) or (viva and viva.alto.tocando))
        pensando = bool(self.ocupado or getattr(escuta, "pensando", False) or getattr(saida, "preparando", False)
                        or (viva and viva.pensando))
        sem_permissao = not getattr(escuta, "permitido", lambda: True)()
        ouvindo = bool(getattr(escuta, "ouvindo", False) or (viva and not (self.mudo or falando or pensando)))
        return {"ouvindo": ouvindo, "falando": falando, "processando": pensando,
                "raciocinando": bool(getattr(ia, "raciocinando", 0)),
                "executando": bool(getattr(self.tarefas, "rodando", "")),
                "autorizacao": bool(getattr(self.autorizacao, "aguardando", False)),
                "sem_conexao": bool(getattr(ia, "sem_conexao", False)),
                "mudo": self.mudo or sem_permissao}

    def situacao(self) -> str:
        """O estado que a tela mostra."""
        self.estados.atualizar(self._fatos())
        return self.estados.atual(time.monotonic())

    def atualizar_visual(self):
        self._conferir_tarefa()
        estado, fatos, agora = self.situacao(), self._fatos(), time.monotonic()
        viva = self.viva if self.viva and self.viva.ativa else None
        saida, escuta = getattr(self.voz, "saida", None), getattr(self.voz, "escuta", None)
        nivel = 0.0
        if estado == "ouvindo":
            nivel = getattr(viva or escuta, "nivel", 0.0)
        elif estado == "falando":
            nivel = getattr(viva.alto if viva else saida, "nivel", 0.0)
        if estado == "repouso":
            chamado = self.config.chamado_ligado
            texto, cor = 'Em repouso: diga "Simão"' if chamado else "Aperte Falar", "#9299A3"
        else:
            texto, cor = ESTADOS[estado].rotulo, self.visual.cores.get(estado) or ESTADOS[estado].cor
        # o aviso de microfone não depende do estado mostrado: nada o esconde
        microfone = ("● Microfone aberto" if fatos["ouvindo"] or (viva and not self.mudo)
                     else "Microfone desativado" if fatos["mudo"] else "")
        if estado != "repouso":
            self._parado_desde = agora
        fraco = 0.45 if self.visual.oled and agora - self._parado_desde > _OLED_PARADO_S else 1.0
        self._poupar_tela(fraco < 1.0, agora)
        self.pantera.fraco = fraco
        self.pantera.definir(estado, nivel)
        if texto != self.situacao_texto.text():
            self.situacao_texto.setText(texto)
            self.situacao_texto.setStyleSheet(f"font-size: 16px; font-weight: 600; color: {cor};")
        self.microfone.setText(microfone)
        for vista in (self.compacto, self.imersivo):
            if vista and vista.isVisible():
                vista.mostrar_estado(estado, nivel, texto, cor, microfone, fraco)
        self._som_da_mudanca(estado)

    def _poupar_tela(self, parado: bool, agora: float):
        """OLED: some o que fica parado aceso e desloca um pouco o rosto."""
        for widget in (self.hora, self.relogio, self.tempo):
            widget.setVisible(not parado)
        passo = int(agora // 60) % 3 - 1 if parado else 0
        self.pantera.setContentsMargins(0, 0, 0, 0)
        self.topo.setContentsMargins(16 + 3 * passo, 24 + 3 * passo, 16 - 3 * passo, 20)

    def _som_da_mudanca(self, estado: str):
        antes, self._estado_antes = getattr(self, "_estado_antes", estado), estado
        if antes == estado:
            return
        nome = {"ouvindo": "escuta_inicio", "autorizacao": "autorizacao", "concluido": "conclusao",
                "falha": "falha"}.get(estado)
        if antes == "ouvindo":
            self.tocar_som("escuta_fim")
        if nome:
            self.tocar_som(nome)

    def tocar_som(self, nome: str):
        if not self.arquivo_visual:
            return  # sem as escolhas do dono não se faz barulho (e os testes ficam mudos)
        overlay = getattr(self, "overlay", None)
        jogando = bool(overlay and overlay.janela.isVisible())
        self.tocador.tocar(nome, self.visual, ocupado=jogando or bool(self.viva and self.viva.ativa))

    def _conferir_tarefa(self):
        rodando = getattr(self.tarefas, "rodando", "")
        antes, self._rodava = self._rodava, rodando
        if not antes or antes == rodando:
            return
        tarefa = next((t for t in self.tarefas.listar() if t.id == antes), None)
        situacao = getattr(getattr(tarefa, "situacao", None), "value", "")
        if situacao == "concluida":
            self.estados.evento("concluido", 2.5, time.monotonic())
        elif situacao in ("falhou", "parcial"):
            self.estados.evento("falha", 4, time.monotonic())

    def trocou_de_provedor(self, frase: str):
        self.estados.evento("trocando", 4, time.monotonic())
        self._mostrar_recado(frase)

    # modos, central e aparência

    def compactar(self):
        if self.compacto is None:
            self.compacto = Compacto(self)
        self.compacto.posicionar()
        self.compacto.show()
        self.hide()
        self.atualizar_visual()

    def expandir(self):
        if self.compacto and self.compacto.isVisible():
            self.compacto.guardar()
            self._gravar_visual()
            self.compacto.hide()
            self.show()

    def ir_para_conversa(self):
        self.expandir()
        self.activateWindow()
        self.campo.setFocus()

    def imergir(self):
        if self.imersivo is None:
            self.imersivo = Imersivo(self)
        self.imersivo.showFullScreen()
        self.atualizar_visual()

    def sair_do_imersivo(self):
        if self.imersivo:
            self.imersivo.hide()

    def falar_agora(self):
        if self.voz:
            self._apertou_falar()

    def _menu_central(self) -> QMenu:
        menu = QMenu(self)
        for rotulo, acao in (("Motores de IA", self.abrir_motores), ("Permissões e ferramentas", self.abrir_permissoes),
                             ("Memória", self.abrir_configuracoes), ("Overlay e tradutor", self.abrir_overlay),
                             ("Aparência e sons", self.abrir_aparencia), ("Desempenho", self.abrir_desempenho)):
            menu.addAction(rotulo).triggered.connect(lambda _=False, a=acao: a())
        return menu

    def abrir_motores(self):
        ia = getattr(self.conversa, "ia", None)
        if ia:
            DialogoMotores(ia, self).exec()

    def abrir_permissoes(self):
        seguranca = getattr(self.conversa, "seguranca", None)
        if seguranca:
            DialogoPermissoes(seguranca, PADRAO, self).exec()

    def abrir_overlay(self):
        if getattr(self, "overlay", None):
            DialogoOverlay(self.overlay, self).exec()

    def abrir_aparencia(self):
        arquivo = self.arquivo_visual
        if arquivo:
            DialogoAparencia(self.visual, arquivo, self.aplicar_visual, self.tocar_som, self).exec()

    def abrir_desempenho(self):
        DialogoDesempenho(getattr(self.conversa, "ia", None), self).exec()

    def ligar_visual(self, arquivo: Path):
        """Carrega as escolhas do dono. Os componentes dividem o mesmo objeto de preferências."""
        self.arquivo_visual = arquivo
        lidas = Visual.carregar(arquivo)
        for nome, valor in vars(lidas).items():
            setattr(self.visual, nome, valor)
        self.aplicar_visual()
        self.estados.evento("inicializando", 1.5, time.monotonic())

    def aplicar_visual(self):
        self.aplicar_tema()
        for vista in (self.pantera, *(v.pantera for v in (self.compacto, self.imersivo) if v)):
            vista.recarregar()
        if self.compacto:
            self.compacto.setWindowOpacity(self.visual.opacidade)

    def _gravar_visual(self):
        if self.arquivo_visual:
            try:
                self.visual.salvar(self.arquivo_visual)
            except OSError as erro:
                log.warning("não gravei a aparência: %s", registro.resumo(erro))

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
        self.setStyleSheet(estilo(self.config.tema, self.visual.escala_texto, self.visual.contraste,
                                  self.visual.oled))
        self.historico.cor_link = cores(self.config.tema)["link"]

    def _pesquisar(self):
        if self.navegador:
            self.mostrar_navegador()
            self.navegador.endereco.setFocus()

    def _enviar_campo(self):
        texto = self.campo.text().strip()
        if texto and not self.ocupado:
            self.campo.clear()
            self.enviar(texto, self.anexo, self.detalhado.isChecked())

    def _criar_imagem(self):
        texto = self.campo.text().strip()
        if texto and not self.ocupado:
            self.campo.clear()
            self.enviar(texto, criar_imagem=True)

    def enviar(self, texto: str, anexo=None, detalhado: bool = False, criar_imagem: bool = False):
        if self.ocupado:
            self._pendente = texto  # falado enquanto ele pensava
            return
        self.ocupado = True
        self.botao_enviar.setEnabled(False)
        self.estado.setText("Pensando...")
        dito = f"{texto}\n[anexo: {anexo.nome}]" if anexo else texto
        self.historico.acrescentar(self.config.nome_usuario or "Você", dito, do_usuario=True)
        extras = {"anexo": anexo, "detalhado": detalhado} if anexo or detalhado else {}
        if criar_imagem:
            extras = {"criar_imagem": True}
        self._numero += 1
        numero = self._atual = self._numero
        self._cancelar = threading.Event()
        threading.Thread(target=self._atender, args=(numero, texto, self._cancelar, self.conversa, extras),
                         daemon=True).start()
        QTimer.singleShot(self.demora_ms, self, lambda: self._demorou(numero))
        QTimer.singleShot(self.limite_ms, self, lambda: self._estourou(numero))

    def _atender(self, numero: int, texto: str, cancelar: threading.Event, conversa, extras=None):
        """Em outro fio. Aconteça o que acontecer, a tela recebe um desfecho."""
        cancelamento.usar(cancelar)
        try:
            fala = conversa.responder(texto, **(extras or {}))
            fala.pedido = numero
        except cancelamento.Cancelada:
            fala = Fala(CANCELADO, pedido=numero)
        except BaseException as erro:  # noqa: BLE001 - pedido sem desfecho trava a tela
            log.error("pedido por texto quebrou: %s", registro.resumo(erro))
            fala = Fala(FALHA, pedido=numero)
        self.respondeu.emit(fala)

    def _demorou(self, numero: int):
        if self.ocupado and numero == self._atual:
            self.historico.acrescentar("Simão", AINDA_PENSANDO)

    def _estourou(self, numero: int):
        if self.ocupado and numero == self._atual:
            log.warning("pedido por texto passou do limite de %d s", self.limite_ms // 1000)
            self._cancelar.set()
            self._atual = 0  # o que vier dele é atrasado
            try:
                self._mostrar_recado(LIMITE)
            finally:
                self._liberar()  # mesmo se o som falhar

    # anexo

    def escolher_anexo(self):
        seguranca = getattr(self.conversa, "seguranca", None)
        if seguranca and seguranca.modo("ler_arquivos") == Modo.NEGAR:  # em "perguntar", a escolha do arquivo responde
            self.historico.acrescentar("Simão", "Ler arquivos está bloqueado em Central, Permissões e ferramentas.")
            return
        caminho, _ = QFileDialog.getOpenFileName(self, "Anexar", "", anexos.FILTRO)
        if caminho:
            threading.Thread(target=self._ler_anexo, args=(caminho,), daemon=True).start()

    def _ler_anexo(self, caminho: str):
        """Em outro fio: um arquivo grande não trava a tela."""
        try:
            self.anexou.emit(anexos.ler(caminho))
        except anexos.ErroAnexo as erro:
            self.nao_anexou.emit(str(erro))
        except Exception as erro:  # noqa: BLE001 - o motivo vai para o registro sem o conteúdo
            log.error("anexo não lido: %s", type(erro).__name__)
            self.nao_anexou.emit("Não consegui ler esse arquivo.")

    def _anexar(self, anexo):
        self.anexo = anexo
        nome = anexo.nome if len(anexo.nome) <= 32 else f"{anexo.nome[:20]}…{anexo.nome[-10:]}"
        self.etiqueta_anexo.setText(f"{nome}  ✕")
        self.etiqueta_anexo.setToolTip("O conteúdo vai para o motor de IA quando você enviar. Clique para tirar.")
        self.etiqueta_anexo.show()
        if anexo.aviso:
            self.historico.acrescentar("Simão", anexo.aviso)

    def _nao_anexou(self, motivo: str):
        self.historico.acrescentar("Simão", motivo)

    def _tirar_anexo(self):
        self.anexo = None
        self.etiqueta_anexo.hide()

    def _liberar(self):
        self.estado.setText("pronto")
        self.botao_enviar.setEnabled(True)
        self.ocupado = False
        if self._pendente:
            texto, self._pendente = self._pendente, ""
            self.enviar(texto)

    def _mostrar_recado(self, texto: str):
        self.historico.acrescentar("Simão", texto)
        for vista in (self.compacto, self.imersivo):
            if vista:
                vista.recado.setText(texto[:160])
        if self.voz:
            self.voz.falar(texto)

    def _mostrar_fala(self, fala: Fala):
        atrasada = bool(fala.pedido) and fala.pedido != self._atual
        texto = f"{ATRASADA} {fala.texto}" if atrasada and fala.texto != CANCELADO else fala.texto
        try:
            self.historico.acrescentar("Simão", texto, fala.links)
            if fala.imagem:
                self.historico.acrescentar_imagem("Simão", fala.imagem)
            if fala.falha:
                self.estados.evento("falha", 4, time.monotonic())
            if fala.provedor:
                self.provedor.setText(f"Usando: {PROVEDORES[fala.provedor]['nome']}")
            if self.voz and not (self.viva and self.viva.ativa):
                self.voz.falar(fala.falado or texto)
        except Exception as erro:  # noqa: BLE001 - som ou tela com defeito não pode prender o pedido
            log.error("resposta não entregue por inteiro: %s", registro.resumo(erro))
        finally:
            if not atrasada:
                self._liberar()

    def abrir_configuracoes(self):
        vozes = self.voz.saida.nomes() if self.voz else ()
        if DialogoConfiguracoes(self.config, self.memoria, self, vozes=vozes,
                                atalho=self.criar_atalho, agenda=self.agenda, remoto=self.remoto,
                                seguranca=getattr(self.conversa, "seguranca", None),
                                overlay=getattr(self, "overlay", None),
                                ia=getattr(self.conversa, "ia", None)).exec():
            self.aplicar_tema()
            self.configurou.emit()

"""A pergunta de autorização e a Central de permissões."""
import threading
import time

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import cancelamento
from ..nucleo.seguranca import CENTRAIS, DE_PASTA, SEM_PERGUNTA, SEMPRE_PERMITIDAS, Modo, Nivel, Pedido, Resposta

ROTULOS = {
    Resposta.ESTA_VEZ: "Só esta vez",
    Resposta.TAREFA: "Durante esta tarefa",
    Resposta.SESSAO: "Até fechar o Simão",
    Resposta.SEMPRE: "Sempre, até eu revogar",
    Resposta.NEGAR: "Negar",
    Resposta.NEGAR_SEMPRE: "Negar sempre",
}
_PLANO = {Resposta.ESTA_VEZ: "Aprovar o plano", Resposta.NEGAR: "Recusar"}
_NIVEIS = {
    Nivel.CONSULTIVO: "1. Consultivo: responde e sugere, não executa",
    Nivel.ASSISTIDO: "2. Assistido: pergunta antes de cada ação",
    Nivel.OPERACIONAL: "3. Operacional: faz o autorizado; você aprova planos",
    Nivel.PROATIVO: "4. Proativo: como o 3, e roda suas rotinas",
    Nivel.AUTONOMO: "5. Autônomo supervisionado: roda planos sem aprovação",
}
_MODOS = {Modo.PERMITIR: "Permitir", Modo.PERGUNTAR: "Perguntar", Modo.NEGAR: "Negar"}


class DialogoAutorizacao(QDialog):
    def __init__(self, pedido: Pedido, parent=None):
        super().__init__(parent)
        self.setWindowTitle("O Simão pede autorização")
        self.setWindowFlag(Qt.WindowStaysOnTopHint)  # o pedido pode vir por voz, com a janela atrás
        self.setMinimumWidth(460)
        self.resposta = Resposta.NEGAR  # fechar, Esc ou Enter sem escolher é não
        linhas = [f"Permissão: {pedido.rotulo}", f"Para quê: {pedido.finalidade}"]
        if pedido.pasta:
            linhas.append(f"Pasta: {pedido.pasta}")
        linhas += [f"O que vai fazer: {pedido.operacao}", f"Risco: {pedido.risco}", f"Atenção: {pedido.riscos}"]
        self.texto = QLabel("\n\n".join(linhas))
        self.texto.setTextFormat(Qt.PlainText)
        self.texto.setWordWrap(True)
        coluna = QVBoxLayout(self)
        coluna.addWidget(self.texto)
        self.botoes = {}
        for resposta in pedido.respostas:
            rotulos = _PLANO if pedido.ferramenta == "tarefa" else ROTULOS
            botao = QPushButton(rotulos[resposta])
            botao.setAutoDefault(resposta == Resposta.NEGAR)
            botao.setDefault(resposta == Resposta.NEGAR)
            botao.clicked.connect(lambda _=False, r=resposta: self._escolher(r))
            coluna.addWidget(botao)
            self.botoes[resposta] = botao

    def _escolher(self, resposta: Resposta):
        self.resposta = resposta
        self.accept()


class PonteAutorizacao(QObject):
    """Quem executa a ferramenta está noutra thread; a pergunta aparece na da tela."""
    _abrir = Signal(object)
    _fechar = Signal()
    mudou = Signal()  # as permissões mudaram

    def __init__(self, parent=None, prazo_s: float = 150.0):  # menor que o prazo do pedido por texto
        super().__init__(parent)
        self.janela = None
        self.aguardando = False  # há pergunta na tela
        self.prazo_s = prazo_s
        self._uma_por_vez = threading.Lock()
        self._abrir.connect(self._mostrar)
        self._fechar.connect(self._desistir)

    def perguntar(self, pedido: Pedido) -> Resposta:
        self.aguardando = True
        try:
            return self._perguntar(pedido)
        finally:
            self.aguardando = False

    def _perguntar(self, pedido: Pedido) -> Resposta:
        if QThread.currentThread() is self.thread():
            janela = DialogoAutorizacao(pedido, self.parent())
            janela.exec()
            return janela.resposta
        with self._uma_por_vez:
            respondeu, saida = threading.Event(), [Resposta.NEGAR]
            self._abrir.emit((pedido, respondeu, saida))
            fim = time.monotonic() + self.prazo_s
            while not respondeu.wait(0.05):
                if cancelamento.cancelada() or time.monotonic() >= fim:
                    self._fechar.emit()
                    cancelamento.conferir()
                    break
            return saida[0]

    def _mostrar(self, dados):
        pedido, respondeu, saida = dados
        pai = self.parent()
        janela = self.janela = DialogoAutorizacao(pedido, pai if isinstance(pai, QWidget) else None)

        def terminou(_):
            saida[0] = janela.resposta
            if self.janela is janela:
                self.janela = None
            janela.deleteLater()
            respondeu.set()

        janela.finished.connect(terminou)
        janela.open()
        janela.raise_()
        janela.activateWindow()

    def _desistir(self):
        if self.janela:
            self.janela.reject()


class DialogoPermissoes(QDialog):
    """Tudo aqui vale na hora, sem botão de salvar: revogar impede a próxima ação."""

    def __init__(self, seguranca, catalogo, parent=None):
        super().__init__(parent)
        self.seguranca, self.catalogo = seguranca, catalogo
        self.setWindowTitle("Permissões e segurança")
        self.resize(640, 560)
        abas = QTabWidget()
        abas.addTab(self._aba_permissoes(), "Permissões")
        abas.addTab(self._aba_pastas(), "Pastas")
        abas.addTab(self._aba_ferramentas(), "Ferramentas")
        abas.addTab(self._aba_historico(), "Histórico")
        restaurar = QPushButton("Restaurar padrões")
        restaurar.clicked.connect(self._restaurar)
        fechar = QPushButton("Fechar")
        fechar.clicked.connect(self.accept)
        rodape = QHBoxLayout()
        rodape.addWidget(restaurar)
        rodape.addStretch()
        rodape.addWidget(fechar)
        coluna = QVBoxLayout(self)
        if seguranca.corrompido:
            aviso = QLabel("O arquivo de permissões estava estragado, por isso tudo foi negado. "
                           "Use “Restaurar padrões” para voltar a funcionar.")
            aviso.setWordWrap(True)
            coluna.addWidget(aviso)
        coluna.addWidget(abas)
        coluna.addLayout(rodape)
        self._atualizar()

    def _aba_permissoes(self) -> QWidget:
        usadas = {p for f in self.catalogo.listar() for p in f.permissoes} | {"microfone", "captura_tela"}
        corpo = QWidget()
        formulario = QFormLayout(corpo)
        formulario.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.nivel = QComboBox()
        for nivel, texto in _NIVEIS.items():
            self.nivel.addItem(texto, int(nivel))
        self.nivel.currentIndexChanged.connect(
            lambda _=0: self.seguranca.definir_nivel(Nivel(self.nivel.currentData())))
        formulario.addRow("Autonomia", self.nivel)
        self.modos = {}
        for nome, rotulo in CENTRAIS.items():
            caixa = QComboBox()
            for modo, texto in _MODOS.items():
                if not (modo == Modo.PERGUNTAR and nome in SEM_PERGUNTA):
                    caixa.addItem(texto, modo.value)
            caixa.currentIndexChanged.connect(lambda _=0, n=nome: self._mudar(n))
            self.modos[nome] = caixa
            formulario.addRow(rotulo if nome in usadas else f"{rotulo} (nada usa ainda)", caixa)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(corpo)
        return area

    def _aba_pastas(self) -> QWidget:
        aba = QWidget()
        coluna = QVBoxLayout(aba)
        nota = QLabel("Downloads, Documentos, Área de Trabalho, Imagens, Músicas e Vídeos já são liberadas "
                      "para leitura. Uma pasta bloqueada vence qualquer liberação.")
        nota.setWordWrap(True)
        self.pastas = QListWidget()
        linha = QHBoxLayout()
        for texto, permitir in (("Liberar pasta...", True), ("Bloquear pasta...", False)):
            botao = QPushButton(texto)
            botao.clicked.connect(lambda _=False, p=permitir: self._escolher_pasta(p))
            linha.addWidget(botao)
        self.remover = QPushButton("Remover")
        self.remover.clicked.connect(self._remover_pasta)
        linha.addWidget(self.remover)
        coluna.addWidget(nota)
        coluna.addWidget(self.pastas)
        coluna.addLayout(linha)
        return aba

    def _aba_ferramentas(self) -> QWidget:
        self.ferramentas = QListWidget()
        for f in self.catalogo.listar():
            if f.nome in SEMPRE_PERMITIDAS:
                continue
            usa = ", ".join(CENTRAIS[p].split(" (")[0].lower() for p in f.permissoes if p in CENTRAIS)
            item = QListWidgetItem(f"{f.descricao}  [R{f.risco.value}]" + (f"  usa: {usa}" if usa else ""))
            item.setData(Qt.UserRole, f.nome)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked if self.seguranca.bloqueada(f.nome) else Qt.Checked)
            self.ferramentas.addItem(item)
        self.ferramentas.itemChanged.connect(
            lambda i: self.seguranca.bloquear_ferramenta(i.data(Qt.UserRole), i.checkState() != Qt.Checked))
        return self.ferramentas

    def _aba_historico(self) -> QWidget:
        self.historico = QListWidget()
        self.historico.setWordWrap(True)
        return self.historico

    def _atualizar(self):
        self.nivel.blockSignals(True)
        self.nivel.setCurrentIndex(self.nivel.findData(int(self.seguranca.nivel)))
        self.nivel.blockSignals(False)
        for nome, caixa in self.modos.items():
            caixa.blockSignals(True)
            caixa.setCurrentIndex(max(caixa.findData(self.seguranca.modo(nome).value), 0))
            caixa.blockSignals(False)
        self.pastas.clear()
        for permissao, pasta, permitir in self.seguranca.regras_de_pasta():
            estado = "Liberada" if permitir else "Bloqueada"
            item = QListWidgetItem(f"{estado}: {pasta}  ({CENTRAIS.get(permissao, permissao)})")
            item.setData(Qt.UserRole, (permissao, pasta))
            self.pastas.addItem(item)
        self.ferramentas.blockSignals(True)
        for i in range(self.ferramentas.count()):
            item = self.ferramentas.item(i)
            item.setCheckState(Qt.Unchecked if self.seguranca.bloqueada(item.data(Qt.UserRole)) else Qt.Checked)
        self.ferramentas.blockSignals(False)
        self.historico.clear()
        for i in reversed(self.seguranca.historico()):
            partes = [i["data"].replace("T", " "), i["ferramenta"], i["risco"], i["estado"].replace("_", " ")]
            partes += [v for v in (i.get("decisao", "").replace("_", " "), i.get("pasta", "")) if v]
            partes += [f"{rotulo} {i[c]}" for c, rotulo in (("tarefa", "tarefa"), ("erro", "erro")) if i.get(c)]
            self.historico.addItem("  |  ".join(partes))

    def _mudar(self, nome: str):
        self.seguranca.definir_modo(nome, Modo(self.modos[nome].currentData()))

    def liberar_pasta(self, pasta, permitir: bool, permissao: str = DE_PASTA[0]):
        self.seguranca.definir_pasta(permissao, pasta, permitir)
        self._atualizar()

    def _escolher_pasta(self, permitir: bool):
        pasta = QFileDialog.getExistingDirectory(self, "Liberar pasta" if permitir else "Bloquear pasta")
        if pasta:
            self.liberar_pasta(pasta, permitir)

    def _remover_pasta(self):
        item = self.pastas.currentItem()
        if item:
            self.seguranca.remover_pasta(*item.data(Qt.UserRole))
            self._atualizar()

    def _restaurar(self):
        self.seguranca.restaurar()
        self._atualizar()

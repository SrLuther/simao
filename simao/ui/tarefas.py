"""A janela de tarefas: o que o Simão está fazendo, por quê, e os controles."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from ..nucleo.seguranca import Estado
from ..nucleo.tarefas import Situacao, nome_de

_BOTOES = (("continuar", "Continuar"), ("pausar", "Pausar"), ("interromper", "Interromper"),
           ("cancelar", "Cancelar"), ("feito", "Já foi feito"), ("refazer", "Pode refazer"),
           ("rotina", "Repetir todo dia..."), ("sem_rotina", "Parar de repetir"))


class DialogoTarefas(QDialog):
    """Não trava a conversa: fica aberta ao lado enquanto a tarefa roda."""

    def __init__(self, gerente, parent=None):
        super().__init__(parent)
        self.gerente = gerente
        self._novidades = set()  # o que já foi mostrado como novo ou em andamento
        self.setWindowTitle("Tarefas")
        self.resize(720, 560)
        self.setStyleSheet("QPushButton:disabled { color: #7a7f8c; border: 1px dashed #5a5f6c; }")
        self.lista = QListWidget()
        self.lista.setMaximumHeight(150)
        self.lista.currentItemChanged.connect(lambda *_: self._mostrar())
        self.detalhe = QPlainTextEdit()
        self.detalhe.setReadOnly(True)
        self.aviso = QLabel()
        self.aviso.setTextFormat(Qt.PlainText)
        self.aviso.setWordWrap(True)
        coluna = QVBoxLayout(self)
        coluna.addWidget(QLabel('Para criar uma, escreva na conversa: "tarefa: ...".'))
        coluna.addWidget(self.lista)
        coluna.addWidget(self.detalhe, 1)
        coluna.addWidget(self.aviso)
        self.botoes = {}
        for i, (chave, texto) in enumerate(_BOTOES):
            if i % 4 == 0:
                linha = QHBoxLayout()
                coluna.addLayout(linha)
            botao = QPushButton(texto)
            botao.setAutoDefault(False)
            botao.clicked.connect(lambda _=False, c=chave: self._agir(c))
            linha.addWidget(botao)
            self.botoes[chave] = botao
        relogio = QTimer(self)
        relogio.timeout.connect(lambda: self.isVisible() and self.atualizar())
        relogio.start(500)
        self.atualizar()

    def _escolhida(self):
        item = self.lista.currentItem()
        return self.gerente.obter(item.data(Qt.UserRole)) if item else None

    def atualizar(self):
        item = self.lista.currentItem()
        escolhida = item.data(Qt.UserRole) if item else None
        tarefas = list(reversed(self.gerente.listar()))
        # uma tarefa que chegou, ou que voltou a andar, passa a ser a mostrada; fora disso vale a sua escolha
        novidades = {(t.id, False) for t in tarefas} | {
            (t.id, True) for t in tarefas if t.situacao in (Situacao.EXECUTANDO, Situacao.AGUARDANDO)}
        chegou = next((t.id for t in tarefas if {(t.id, False), (t.id, True)} & (novidades - self._novidades)), None)
        self._novidades = novidades
        escolhida = chegou or escolhida
        self.lista.blockSignals(True)
        if [self.lista.item(i).data(Qt.UserRole) for i in range(self.lista.count())] != [t.id for t in tarefas]:
            self.lista.clear()
            for t in tarefas:
                item = QListWidgetItem()
                item.setData(Qt.UserRole, t.id)
                self.lista.addItem(item)
        for i, t in enumerate(tarefas):
            repete = f", todo dia às {t.rotina}" if t.rotina else ""
            self.lista.item(i).setText(f"{t.objetivo}  [{nome_de(t.situacao)}{repete}]")
            if t.id == escolhida or (escolhida is None and i == 0):
                self.lista.setCurrentRow(i)
        self.lista.blockSignals(False)
        if chegou:
            self.lista.scrollToItem(self.lista.currentItem())
        self._mostrar()

    def _mostrar(self):
        t = self._escolhida()
        texto = f"Identificador: {t.id}\n\n{self.gerente.explicar(t.id)}" if t else ""
        if texto != self.detalhe.toPlainText():
            self.detalhe.setPlainText(texto)
        aberta = bool(t) and t.situacao not in (Situacao.CONCLUIDA, Situacao.CANCELADA)
        andando = bool(t) and t.situacao in (Situacao.EXECUTANDO, Situacao.AGUARDANDO)
        duvida = bool(t) and any(p.estado == Estado.INDETERMINADA for p in t.passos)
        pode = {"continuar": aberta and not andando and t.situacao != Situacao.CANCELANDO,
                "pausar": andando, "interromper": andando,
                "cancelar": aberta and t.situacao != Situacao.CANCELANDO,
                "feito": duvida and not andando, "refazer": duvida and not andando,
                "rotina": bool(t) and t.situacao == Situacao.CONCLUIDA and not t.rotina,
                "sem_rotina": bool(t and t.rotina)}
        for chave, botao in self.botoes.items():
            botao.setEnabled(bool(pode[chave]))

    def _agir(self, chave: str):
        t = self._escolhida()
        if not t:
            return
        aviso = ""
        if chave == "continuar":
            aviso = self.gerente.continuar(t.id)
        elif chave in ("pausar", "interromper", "cancelar"):
            aviso = getattr(self.gerente, chave)(t.id)
        elif chave in ("feito", "refazer"):
            passo = next(p for p in t.passos if p.estado == Estado.INDETERMINADA)
            self.gerente.resolver(t.id, passo.numero, feito=chave == "feito")
        elif chave == "sem_rotina":
            self.gerente.remover_rotina(t.id)
        else:
            aviso = self._repetir(t.id)
        self.aviso.setText(aviso)
        self.atualizar()

    def _repetir(self, ident: str) -> str:
        hora, ok = QInputDialog.getText(self, "Repetir todo dia", "Horário (por exemplo 08:00):")
        if not ok:
            return ""
        try:
            self.gerente.tornar_rotina(ident, hora.strip())
        except ValueError as erro:
            return f"Não deu: {erro}."
        return ("Combinado. Só roda com o Simão aberto, no nível Proativo ou Autônomo, "
                "e sem abrir pergunta de autorização.")

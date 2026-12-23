"""Telas da agenda: ver e apagar compromissos; conectar o Google Agenda."""
import threading

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..google_agenda import ErroGoogle


class PainelAgenda(QWidget):
    """Os compromissos, ao lado da conversa."""

    def __init__(self, agenda, parent=None):
        super().__init__(parent)
        self.agenda = agenda
        self._mostrados = None
        self.vazia = QLabel("Nenhum compromisso marcado.")
        self.lista = QListWidget()
        self.lista.setWordWrap(True)
        apagar = QPushButton("Apagar")
        apagar.clicked.connect(self.apagar)
        botoes = QHBoxLayout()
        botoes.addWidget(apagar)
        botoes.addStretch(1)
        corpo = QVBoxLayout(self)
        corpo.addWidget(self.vazia)
        corpo.addWidget(self.lista, 1)
        corpo.addLayout(botoes)
        self.atualizar()

    def atualizar(self):
        """Refaz a lista só quando algo mudou, para não perder o item selecionado."""
        itens = [(c.id, self.agenda.descrever(c) + (" (Google)" if c.de_fora else "")
                  + (" (já avisado)" if c.avisado else "")) for c in self.agenda.listar()]
        if itens == self._mostrados:
            return
        self._mostrados = itens
        self.lista.clear()
        for id, texto in itens:
            item = QListWidgetItem(texto)
            item.setData(Qt.UserRole, id)
            self.lista.addItem(item)
        self.vazia.setVisible(not self.lista.count())

    def apagar(self):
        item = self.lista.currentItem()
        if not item:
            return
        id = item.data(Qt.UserRole)
        if any(c.id == id and c.de_fora for c in self.agenda.listar()):
            pergunta = f"Esse veio do Google Agenda. Apagar lá também?\n\n{item.text()}"
            if QMessageBox.question(self, "Agenda", pergunta) != QMessageBox.Yes:
                return
        self.agenda.apagar(id)
        self.atualizar()
        threading.Thread(target=self.agenda.sincronizar, daemon=True).start()


class DialogoGoogle(QDialog):
    terminou = Signal(str)

    def __init__(self, agenda, parent=None):
        super().__init__(parent)
        self.agenda = agenda
        self.setWindowTitle("Google Agenda")
        self.resize(480, 240)
        self.google_estado = QLabel()
        self.google_estado.setWordWrap(True)
        self.google_id = QLineEdit()
        self.google_id.setPlaceholderText("ID do cliente (passo a passo em docs/google-agenda.md)")
        self.google_segredo = QLineEdit()
        self.google_segredo.setEchoMode(QLineEdit.Password)
        self.google_segredo.setPlaceholderText("segredo do cliente")
        self.google_botao = QPushButton()
        self.google_botao.clicked.connect(self._alternar)
        fechar = QPushButton("Fechar")
        fechar.clicked.connect(self.reject)
        corpo = QVBoxLayout(self)
        for campo in (self.google_estado, self.google_id, self.google_segredo, self.google_botao):
            corpo.addWidget(campo)
        corpo.addStretch(1)
        corpo.addWidget(fechar, 0, Qt.AlignRight)
        self.terminou.connect(self._mostrar)
        self._parar = threading.Event()
        self.finished.connect(self._parar.set)  # fechar a janela desiste da espera
        self._mostrar("")

    def _mostrar(self, problema: str):
        ligado = self.agenda.google_ligado
        if ligado:
            self.google_segredo.clear()
        padrao = ("Conectado: a agenda vale nos dois lugares." if ligado
                  else "Desligado. A agenda fica só neste computador.")
        self.google_estado.setText(problema or padrao)
        self.google_botao.setText(f"{'Desconectar' if ligado else 'Conectar'} Google Agenda")
        self.google_botao.setEnabled(True)
        for campo in (self.google_id, self.google_segredo):
            campo.setVisible(not ligado)

    def _alternar(self):
        ligado = self.agenda.google_ligado
        cliente, segredo = self.google_id.text(), self.google_segredo.text()
        self.google_botao.setEnabled(False)
        self.google_estado.setText("Desconectando..." if ligado else "Termine a autorização no navegador...")

        def tarefa():
            problema = ""
            try:
                if not ligado:
                    self.agenda.conectar(cliente, segredo, self._parar)
                    problema = self.agenda.problema
                elif not self.agenda.desconectar():
                    problema = ("Desconectado aqui, mas não consegui avisar o Google. "
                                "Remova o acesso em myaccount.google.com/permissions.")
            except ErroGoogle as erro:
                problema = str(erro)
            except OSError:
                problema = "Não consegui gravar a conexão neste computador."
            try:
                self.terminou.emit(problema)
            except RuntimeError:
                pass  # a janela já foi fechada

        threading.Thread(target=tarefa, daemon=True).start()

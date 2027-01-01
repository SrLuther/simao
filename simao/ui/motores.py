"""Painel dos motores de IA (etapa 2C). Só mostra o que foi medido ou informado; o resto, "Não informada"."""
import logging
import threading
from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QWidget,
    QVBoxLayout,
)

from .. import chaves
from ..motores.catalogo import HOMOLOGADOS, RECUSADOS
from ..motores.estado import FUNCOES

_ESTILO = """
QDialog { background: #080C12; }
QLabel, QCheckBox { color: #E6EDF5; }
QLabel#destaque { color: #00D9EF; font-weight: bold; }
QTableWidget, QListWidget, QLineEdit, QComboBox {
    background: #18222D; color: #E6EDF5; border: 1px solid #2A3846; border-radius: 6px;
    selection-background-color: #00D9EF; selection-color: #080C12; }
QHeaderView::section { background: #080C12; color: #00D9EF; border: none; padding: 4px; }
QPushButton { background: #18222D; color: #E6EDF5; border: 1px solid #2A3846; border-radius: 6px; padding: 5px 10px; }
QPushButton:hover { border-color: #00D9EF; }
QPushButton:disabled, QLineEdit:disabled { color: #66788A; }
QTabWidget::pane { border: 1px solid #2A3846; }
QTabBar::tab { background: #080C12; color: #E6EDF5; padding: 6px 16px; }
QTabBar::tab:selected { color: #00D9EF; border-bottom: 2px solid #00D9EF; }
"""
_COLUNAS = ("Provedor", "Situação", "Modelo", "Latência", "Cota restante", "Pedidos hoje")


class DialogoMotores(QDialog):
    _testou = Signal(str)

    def __init__(self, ia, parent=None, testar=chaves.testar):
        super().__init__(parent)
        self.ia, self.estado, self._testar = ia, ia.estado, testar
        self.setWindowTitle("Motores de IA")
        self.setStyleSheet(_ESTILO)
        self.resize(900, 720)
        fora = QVBoxLayout(self)
        self.ativo = QLabel(objectName="destaque")
        fora.addWidget(self.ativo)
        self.abas = QTabWidget()
        fora.addWidget(self.abas, 1)
        provedores, escolha = QWidget(), QWidget()
        self.abas.addTab(provedores, "Provedores")
        self.abas.addTab(escolha, "Como escolher e histórico")
        coluna, outra = QVBoxLayout(provedores), QVBoxLayout(escolha)
        escolhas = QFormLayout()
        self.modo = self._caixa([("Preferencial: meu favorito, e os outros se ele falhar", "preferencial"),
                                 ("Automático: o Simão escolhe pelo desempenho", "automatico"),
                                 ("Manual: só o que eu escolher", "manual")], self.estado.modo,
                                lambda: self._definir("modo", self.modo.currentData()))
        escolhas.addRow("Modo", self.modo)
        nomes = [(p.nome, i) for i, p in HOMOLOGADOS.items()]
        self.manual = self._caixa(nomes, self.estado.manual or "gemini",
                                  lambda: self._definir("manual", self.manual.currentData()))
        escolhas.addRow("No modo manual, usar", self.manual)
        self.funcoes = {}
        for funcao, rotulo in FUNCOES.items():
            caixa = self._caixa([("o favorito", "")] + nomes, self.estado.funcoes.get(funcao, ""), self._funcoes)
            self.funcoes[funcao] = caixa
            escolhas.addRow(f"{rotulo}: começar por", caixa)
        self.adaptativo = QCheckBox("No automático, aprender com o tempo de resposta e as falhas")
        self.adaptativo.setChecked(self.estado.adaptativo)
        self.adaptativo.toggled.connect(lambda v: self._definir("adaptativo", v))
        escolhas.addRow(self.adaptativo)
        outra.addLayout(escolhas)

        self.tabela = QTableWidget(0, len(_COLUNAS))
        self.tabela.setHorizontalHeaderLabels(_COLUNAS)
        self.tabela.verticalHeader().hide()
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.itemSelectionChanged.connect(self._detalhar)
        self.tabela.verticalHeader().setDefaultSectionSize(26)
        self.tabela.setMinimumHeight(26 * len(HOMOLOGADOS) + 34)
        coluna.addWidget(self.tabela, 1)

        ordem = QHBoxLayout()
        self.ligar = self._botao("Ligar ou desligar", self._ligar, ordem)
        self.subir = self._botao("Subir", lambda: self._mover(-1), ordem)
        self.descer = self._botao("Descer", lambda: self._mover(1), ordem)
        self._botao("Atualizar", self.atualizar, ordem)
        ordem.addStretch(1)
        coluna.addLayout(ordem)

        self.detalhe = QLabel()
        self.detalhe.setWordWrap(True)
        self.detalhe.setTextFormat(Qt.PlainText)
        self.detalhe.setTextInteractionFlags(Qt.TextSelectableByMouse)
        coluna.addWidget(self.detalhe)
        campos = QFormLayout()
        self.chave = QLineEdit()
        self.chave.setEchoMode(QLineEdit.Password)
        self.conta = QLineEdit()
        campos.addRow("Chave nova", self.chave)
        campos.addRow("Identificador da conta", self.conta)
        self.modelos = {}
        for tipo, rotulo in (("texto", "Modelo de conversa"), ("pensador", "Modelo de raciocínio"),
                             ("visao", "Modelo de imagem")):
            self.modelos[tipo] = QLineEdit()
            campos.addRow(rotulo, self.modelos[tipo])
        coluna.addLayout(campos)
        acoes = QHBoxLayout()
        self.guardar = self._botao("Guardar", self._guardar, acoes)
        self.remover = self._botao("Remover chave", self._remover, acoes)
        self.testar = self._botao("Testar", self._teste, acoes)
        self.resultado = QLabel()
        self.resultado.setWordWrap(True)
        acoes.addWidget(self.resultado, 1)
        coluna.addLayout(acoes)

        outra.addWidget(QLabel("Trocas de provedor"))
        self.historico = QListWidget()
        outra.addWidget(self.historico, 1)
        self.custo = QLabel("Consumo financeiro: R$ 0,00. O Simão só chama planos gratuitos.", objectName="destaque")
        fora.addWidget(self.custo)
        self.recusados = QLabel("Ficaram de fora: " + "; ".join(f"{n} ({m})" for n, m, _ in RECUSADOS) + ".")
        self.recusados.setWordWrap(True)
        outra.addWidget(self.recusados)

        self._testou.connect(self._testado)
        self.atualizar()
        self.tabela.selectRow(0)

    def _caixa(self, itens, atual, ao_escolher) -> QComboBox:
        caixa = QComboBox()
        for rotulo, valor in itens:
            caixa.addItem(rotulo, valor)
        caixa.setCurrentIndex(max(caixa.findData(atual), 0))
        caixa.activated.connect(lambda _=0: ao_escolher())
        return caixa

    def _botao(self, texto, acao, linha) -> QPushButton:
        botao = QPushButton(texto)
        botao.setAutoDefault(False)
        botao.clicked.connect(lambda _=False: acao())
        linha.addWidget(botao)
        return botao

    def _definir(self, nome, valor):
        self.estado.definir(nome, valor)
        if nome == "modo" and valor == "manual":
            self.estado.definir("manual", self.manual.currentData())
        self.atualizar()

    def _funcoes(self):
        self.estado.definir("funcoes", {f: c.currentData() for f, c in self.funcoes.items() if c.currentData()})

    def escolhido(self) -> str:
        linha = self.tabela.currentRow()
        return self.tabela.item(linha, 0).data(Qt.UserRole) if linha >= 0 else ""

    def selecionar(self, provedor: str):
        self.tabela.selectRow(self.estado.ordenados().index(provedor))

    def atualizar(self):
        antes, e = self.escolhido(), self.estado
        self.tabela.blockSignals(True)
        self.tabela.setRowCount(len(HOMOLOGADOS))
        for linha, p in enumerate(e.ordenados()):
            _, tempo, n = e.metricas(p)
            valores = (HOMOLOGADOS[p].nome, self.ia.situacao(p), self.ia.modelo(p, "texto"),
                       f"{tempo:.1f} s".replace(".", ",") if tempo and n else "sem medida", e.cota(p),
                       str(e.consumo_hoje(p)))
            for c, valor in enumerate(valores):
                item = QTableWidgetItem(valor)
                item.setData(Qt.UserRole, p)
                self.tabela.setItem(linha, c, item)
        self.tabela.blockSignals(False)
        if antes:
            self.selecionar(antes)
        self._detalhar()
        usado = self.ia.ultimo
        self.ativo.setText(f"Em uso: {HOMOLOGADOS[usado].nome}, modelo {self.ia.modelo(usado, 'texto')}"
                           if usado else "Ainda não houve pedido nesta sessão.")
        self.historico.clear()
        for h in reversed(e.historico):
            try:
                quando = datetime.fromtimestamp(h["quando"]).strftime("%d/%m %H:%M")
                self.historico.addItem(f"{quando}  {HOMOLOGADOS[h['de']].nome} → {HOMOLOGADOS[h['para']].nome}: "
                                       f"{h['motivo']}")
            except (KeyError, TypeError, ValueError, OSError):
                continue  # linha antiga ou estragada não derruba o painel

    def _detalhar(self):
        p = self.escolhido()
        if not p:
            return
        d, e = HOMOLOGADOS[p], self.estado
        principal = p in ("nvidia", "gemini")
        capacidades = "conversa, raciocínio, tradução" + (", imagem" if d.modelos.get("visao") else "")
        chave = ("cadastrada na tela de configurações" if self.ia.chave(p) else "não cadastrada") if principal \
            else e.mascarada(p) or "não cadastrada"
        self.detalhe.setText("\n".join(filter(None, (
            f"{d.nome}. Chave: {chave}. Faz: {capacidades}.",
            f"Limite publicado: {d.cota}.", d.aviso, f"Fonte: {d.fonte}"))))
        self.chave.clear()
        self.chave.setEnabled(not principal)
        self.remover.setEnabled(self.chave.isEnabled())
        self.conta.setEnabled(d.conta)
        self.conta.setText(e.conta(p) if d.conta else "")
        for tipo, campo in self.modelos.items():
            campo.setText(e.modelo(p, tipo))
            campo.setPlaceholderText(d.modelos.get(tipo, "não disponível"))
            campo.setEnabled(tipo in d.modelos)
        self.resultado.clear()

    def _ligar(self):
        p = self.escolhido()
        self.estado.ativar(p, not self.estado.ativo(p))
        self.atualizar()

    def _mover(self, passo: int):
        p, ordem = self.escolhido(), self.estado.ordenados()
        novo = min(max(ordem.index(p) + passo, 0), len(ordem) - 1)
        ordem.remove(p)
        ordem.insert(novo, p)
        self.estado.definir("ordem", ordem)
        self.atualizar()

    def _guardar(self):
        p, chave, conta = self.escolhido(), self.chave.text().strip(), self.conta.text().strip()
        modelos = {t: c.text().strip() for t, c in self.modelos.items() if c.isEnabled()}
        try:
            if HOMOLOGADOS[p].conta:
                self.estado.definir_conta(p, conta)
            if chave:
                self.estado.guardar_chave(p, chave)
        except ValueError as erro:
            self.resultado.setText(str(erro))
            return
        except OSError:
            self.resultado.setText("O Windows não conseguiu proteger a chave; nada foi guardado.")
            return
        for tipo, modelo in modelos.items():
            if modelo != self.estado.modelo(p, tipo):
                self.estado.definir_modelo(p, tipo, modelo)
        self.atualizar()
        self.resultado.setText("Guardado.")

    def _remover(self):
        self.estado.remover_chave(self.escolhido())
        self.atualizar()

    def _teste(self):
        p = self.escolhido()
        argumentos = (p, self.chave.text().strip() or self.ia.chave(p), self.ia.modelo(p, "texto"))
        extra = {"conta": self.conta.text().strip()} if HOMOLOGADOS[p].conta else {}
        self.testar.setEnabled(False)
        self.resultado.setText("Testando...")

        def tarefa():
            try:
                _, frase = self._testar(*argumentos, **extra)
            except Exception:  # noqa: BLE001 - o botão não pode ficar preso
                logging.getLogger(__name__).exception("falha ao testar a chave")
                frase = "Não consegui testar agora."
            try:
                self._testou.emit(frase)
            except RuntimeError:  # a tela já foi fechada
                pass

        threading.Thread(target=tarefa, daemon=True).start()

    def _testado(self, frase: str):
        self.testar.setEnabled(True)
        self.resultado.setText(frase)

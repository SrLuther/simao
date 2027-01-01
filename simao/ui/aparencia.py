"""Aparência e sons (etapa 2D). Cada mudança vale na hora e é gravada."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from ..visual import sons
from ..visual.estados import ESTADOS
from ..visual.pantera import Pantera
from ..visual.preferencias import PERFIS


class DialogoAparencia(QDialog):
    def __init__(self, prefs, arquivo, ao_mudar=lambda: None, tocar=lambda nome: None, parent=None):
        super().__init__(parent)
        self.prefs, self.arquivo, self.ao_mudar = prefs, arquivo, ao_mudar
        self._montando = True
        self.setWindowTitle("Aparência e sons")
        fora = QHBoxLayout(self)
        formulario = QFormLayout()
        lado = QVBoxLayout()
        fora.addLayout(formulario, 1)
        fora.addLayout(lado)

        self.previa = Pantera(prefs)
        self.previa.setFixedSize(280, 300)
        lado.addWidget(self.previa)
        self.estado = QComboBox()
        for nome, a in ESTADOS.items():
            self.estado.addItem(a.rotulo, nome)
        self.estado.currentIndexChanged.connect(lambda _: self.previa.definir(self.estado.currentData(), 0.08))
        lado.addWidget(self.estado)
        linha = QHBoxLayout()
        cor = QPushButton("Cor dos olhos neste estado")
        cor.clicked.connect(lambda _=False: self._escolher_cor())
        linha.addWidget(cor)
        lado.addLayout(linha)
        lado.addStretch(1)

        self.perfil = QComboBox()
        for chave, nome in PERFIS.items():
            self.perfil.addItem(nome, chave)
        self.perfil.currentIndexChanged.connect(lambda _: self._definir("perfil", self.perfil.currentData()))
        formulario.addRow("Perfil de desempenho", self.perfil)
        self.intensidade = self._regua(formulario, "Intensidade dos olhos", "intensidade", 20, 100, 100)
        self.velocidade = self._regua(formulario, "Velocidade das transições", "velocidade", 25, 300, 100)
        self.animacoes = self._marca(formulario, "Animar o personagem", "animacoes")
        self.reduzido = self._marca(formulario, "Movimento reduzido (sem pulsar nem piscar)", "movimento_reduzido")
        self.oled = self._marca(formulario, "Modo OLED (preto total e repouso escurecido)", "oled")
        self.contraste = self._marca(formulario, "Mais contraste", "contraste")
        self.escala = self._regua(formulario, "Tamanho do texto", "escala_texto", 80, 160, 1)
        self.opacidade = self._regua(formulario, "Opacidade do modo compacto", "opacidade", 30, 100, 100)
        self.ligado = self._marca(formulario, "Sons do Simão", "sons")
        self.volume = self._regua(formulario, "Volume dos sons (não muda a voz)", "volume", 0, 100, 100)
        self.sons = {}
        for nome, (rotulo, _) in sons.SONS.items():
            caixa = QCheckBox(rotulo)
            caixa.toggled.connect(lambda v, n=nome: self._som(n, v))
            self.sons[nome] = caixa
            formulario.addRow(caixa)
        self.amostra = QComboBox()
        for nome, (rotulo, _) in sons.SONS.items():
            self.amostra.addItem(rotulo, nome)
        self.amostra.setCurrentIndex(self.amostra.findData("conclusao"))
        self.ouvir = QPushButton("Ouvir")
        self.ouvir.clicked.connect(lambda _=False: tocar(self.amostra.currentData()))
        linha_som = QHBoxLayout()
        linha_som.addWidget(self.amostra, 1)
        linha_som.addWidget(self.ouvir)
        formulario.addRow("Amostra", linha_som)
        self.restaurar = QPushButton("Restaurar o padrão")
        self.restaurar.clicked.connect(lambda _=False: self._restaurar())
        formulario.addRow(self.restaurar)
        self._preencher()

    def _regua(self, formulario, rotulo, nome, menor, maior, divisor) -> QSlider:
        regua = QSlider(Qt.Horizontal)
        regua.setRange(menor, maior)
        regua.valueChanged.connect(lambda v: self._definir(nome, v / divisor if divisor > 1 else v))
        regua.divisor, regua.nome = divisor, nome
        formulario.addRow(rotulo, regua)
        return regua

    def _marca(self, formulario, rotulo, nome) -> QCheckBox:
        caixa = QCheckBox(rotulo)
        caixa.toggled.connect(lambda v: self._definir(nome, v))
        caixa.nome = nome
        formulario.addRow(caixa)
        return caixa

    def _preencher(self):
        self._montando = True
        p = self.prefs
        self.perfil.setCurrentIndex(self.perfil.findData(p.perfil))
        for regua in (self.intensidade, self.velocidade, self.escala, self.opacidade, self.volume):
            regua.setValue(round(getattr(p, regua.nome) * regua.divisor))
        for caixa in (self.animacoes, self.reduzido, self.oled, self.contraste, self.ligado):
            caixa.setChecked(getattr(p, caixa.nome))
        for nome, caixa in self.sons.items():
            caixa.setChecked(nome not in p.sons_desligados)
        self._montando = False
        self.previa.recarregar()

    def _definir(self, nome, valor):
        if not self._montando:
            setattr(self.prefs, nome, valor)
            self._gravar()

    def _som(self, nome, ligado):
        if not self._montando:
            desligados = set(self.prefs.sons_desligados) - {nome}
            self.prefs.sons_desligados = sorted(desligados if ligado else desligados | {nome})
            self._gravar()

    def _gravar(self):
        self.prefs.salvar(self.arquivo)
        self.previa.recarregar()
        self.ao_mudar()

    def definir_cor(self, cor: str):
        self.prefs.cores = {**self.prefs.cores, self.estado.currentData(): cor}
        self._gravar()

    def _escolher_cor(self):
        atual = self.prefs.cores.get(self.estado.currentData()) or ESTADOS[self.estado.currentData()].cor
        cor = QColorDialog.getColor(QColor(atual), self, "Cor dos olhos")
        if cor.isValid():
            self.definir_cor(cor.name())

    def _restaurar(self):
        self.prefs.restaurar()
        self._preencher()
        self._gravar()

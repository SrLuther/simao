"""Quanto o Simão está gastando agora, medido no próprio processo."""
import ctypes
import time
from ctypes import wintypes

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QFormLayout, QLabel

from ..ia import PROVEDORES


class _Memoria(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
        (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "a", "b", "c", "d",
                                       "PagefileUsage", "PeakPagefileUsage")]


def memoria_mb() -> float:
    """Conjunto de trabalho do processo; 0 se o Windows não disser."""
    try:
        dados = _Memoria(cb=ctypes.sizeof(_Memoria))
        atual = ctypes.windll.kernel32.GetCurrentProcess
        atual.restype = wintypes.HANDLE
        ler = ctypes.windll.psapi.GetProcessMemoryInfo
        ler.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        return dados.WorkingSetSize / 1048576 if ler(atual(), ctypes.byref(dados), dados.cb) else 0.0
    except (AttributeError, OSError):
        return 0.0


class DialogoDesempenho(QDialog):
    def __init__(self, ia=None, parent=None):
        super().__init__(parent)
        self.ia = ia
        self.setWindowTitle("Desempenho")
        formulario = QFormLayout(self)
        self.memoria, self.processador, self.latencia = QLabel(), QLabel("medindo..."), QLabel()
        formulario.addRow("Memória em uso", self.memoria)
        formulario.addRow("Processador (este programa)", self.processador)
        formulario.addRow("Tempo de resposta da IA", self.latencia)
        self._antes = (time.monotonic(), time.process_time())
        relogio = QTimer(self)
        relogio.timeout.connect(self.atualizar)
        relogio.start(2000)
        self.atualizar()

    def atualizar(self):
        mb = memoria_mb()
        self.memoria.setText(f"{mb:.0f} MB" if mb else "não informada")
        agora = (time.monotonic(), time.process_time())
        passou = agora[0] - self._antes[0]
        if passou > 0.5:
            self.processador.setText(f"{(agora[1] - self._antes[1]) / passou * 100:.1f}% de um núcleo")
            self._antes = agora
        linhas = []
        for p, dados in PROVEDORES.items():
            if self.ia:
                _, tempo, n = self.ia.estado.metricas(p)
                if n and tempo:
                    linhas.append(f"{dados['nome']}: {tempo:.1f} s ({n} pedidos)")
        self.latencia.setText("\n".join(linhas) or "sem pedidos medidos ainda")

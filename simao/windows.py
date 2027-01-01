"""Integração com o Windows: tecla global, iniciar junto e atalho."""
import ctypes
import winreg
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import QAbstractNativeEventFilter, QFile

from . import atalhos

_CHAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
_WM_HOTKEY, _ID = 0x0312, 0x5143
_CTRL_ALT_SEM_REPETIR = 0x0002 | 0x0001 | 0x4000
_SEM_REPETIR, _PRIMEIRO = 0x4000, 0x5200


class _Filtro(QAbstractNativeEventFilter):
    def __init__(self, acao):
        super().__init__()
        self.acao = acao

    def nativeEventFilter(self, tipo, mensagem):
        msg = wintypes.MSG.from_address(int(mensagem))
        if msg.message == _WM_HOTKEY and msg.wParam == _ID:
            self.acao()
        return False, 0


def registrar_tecla_global(app, acao) -> bool:
    """Ctrl+Alt+S. Falso se outro programa já usa a combinação."""
    if not ctypes.windll.user32.RegisterHotKey(None, _ID, _CTRL_ALT_SEM_REPETIR, ord("S")):
        return False
    app._filtro_tecla = _Filtro(acao)
    app.installNativeEventFilter(app._filtro_tecla)
    return True


class Atalhos:
    """Os atalhos globais do overlay. Registrar de novo solta os anteriores."""

    def __init__(self, app, user32=None):
        self.user32 = user32 or ctypes.windll.user32
        self._acoes = {}
        self.filtro = _Filtros(self.disparar)
        app.installNativeEventFilter(self.filtro)

    def registrar(self, pedidos: dict) -> list[str]:
        """pedidos: nome -> (texto do atalho, ação). Devolve os nomes que não deu para registrar."""
        for ident in list(self._acoes):
            self.user32.UnregisterHotKey(None, ident)
        self._acoes = {}
        falhas = []
        for n, (nome, (texto, acao)) in enumerate(pedidos.items()):
            try:
                modificadores, tecla = atalhos.interpretar(texto)
            except ValueError:
                falhas.append(nome)
                continue
            if self.user32.RegisterHotKey(None, _PRIMEIRO + n, modificadores | _SEM_REPETIR, tecla):
                self._acoes[_PRIMEIRO + n] = acao
            else:
                falhas.append(nome)
        return falhas

    def disparar(self, ident: int):
        acao = self._acoes.get(ident)
        if acao:
            acao()


class _Filtros(QAbstractNativeEventFilter):
    def __init__(self, disparar):
        super().__init__()
        self.disparar = disparar

    def nativeEventFilter(self, tipo, mensagem):
        msg = wintypes.MSG.from_address(int(mensagem))
        if msg.message == _WM_HOTKEY:
            self.disparar(msg.wParam)
        return False, 0


def iniciar_com_windows(ligado: bool, exe: str, registro=winreg) -> None:
    with registro.OpenKey(registro.HKEY_CURRENT_USER, _CHAVE, 0, registro.KEY_SET_VALUE) as chave:
        if ligado:
            registro.SetValueEx(chave, "Simao", 0, registro.REG_SZ, f'"{exe}"')
        else:
            try:
                registro.DeleteValue(chave, "Simao")
            except FileNotFoundError:
                pass


def criar_atalho(exe: str, area_de_trabalho: Path) -> Path:
    atalho = Path(area_de_trabalho) / "Simão.lnk"
    atalho.unlink(missing_ok=True)
    if not QFile.link(exe, str(atalho)):
        raise OSError("não foi possível criar o atalho")
    return atalho


class _Blob(ctypes.Structure):
    _fields_ = [("tamanho", wintypes.DWORD), ("dados", ctypes.POINTER(ctypes.c_char))]


def _dpapi(funcao: str, dados: bytes) -> bytes:
    """Cifra do próprio Windows, presa à conta do usuário neste computador."""
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    copia = ctypes.create_string_buffer(dados, len(dados))
    entrada = _Blob(len(dados), ctypes.cast(copia, ctypes.POINTER(ctypes.c_char)))
    saida = _Blob()
    if not getattr(crypt32, funcao)(ctypes.byref(entrada), None, None, None, None, 1, ctypes.byref(saida)):
        raise ctypes.WinError(ctypes.get_last_error())  # 1: nunca abrir janela
    try:
        return ctypes.string_at(saida.dados, saida.tamanho)
    finally:
        kernel32.LocalFree(saida.dados)


def proteger(dados: bytes) -> bytes:
    return _dpapi("CryptProtectData", dados)


def desproteger(dados: bytes) -> bytes:
    return _dpapi("CryptUnprotectData", dados)

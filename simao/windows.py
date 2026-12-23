"""Integração com o Windows: tecla global, iniciar junto e atalho."""
import ctypes
import winreg
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import QAbstractNativeEventFilter, QFile

_CHAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
_WM_HOTKEY, _ID = 0x0312, 0x5143
_CTRL_ALT_SEM_REPETIR = 0x0002 | 0x0001 | 0x4000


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

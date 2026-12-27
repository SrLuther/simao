"""Uma cópia do Simão por vez; abrir de novo traz a que já está aberta."""
import ctypes
import getpass
from ctypes import wintypes

from PySide6.QtNetwork import QLocalServer, QLocalSocket

NOME = "Simao-instancia"
_JA_EXISTE = 183


def _kernel32():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    return k


def adquirir(nome: str = NOME):
    """A trava desta cópia, ou None se já há outra. O Windows a solta quando o processo acaba."""
    k = _kernel32()
    trava = k.CreateMutexW(None, False, f"Local\\{nome}")
    if ctypes.get_last_error() == _JA_EXISTE:
        k.CloseHandle(trava)
        return None
    return trava or -1  # se o Windows não deixar criar, abre assim mesmo


def soltar(trava):
    if trava != -1:
        _kernel32().CloseHandle(trava)


def _canal(nome: str) -> str:
    return f"{nome}-{getpass.getuser()}"


def atender(nome: str, mostrar) -> QLocalServer:
    servidor = QLocalServer()
    servidor.setSocketOptions(QLocalServer.UserAccessOption)

    def chegou():
        conexao = servidor.nextPendingConnection()
        if conexao:
            conexao.disconnectFromServer()
        mostrar()

    servidor.newConnection.connect(chegou)
    servidor.listen(_canal(nome))
    return servidor


def chamar(nome: str = NOME) -> bool:
    ctypes.windll.user32.AllowSetForegroundWindow(-1)  # deixa a outra cópia vir para a frente
    conexao = QLocalSocket()
    conexao.connectToServer(_canal(nome))
    achou = conexao.waitForConnected(500)
    conexao.disconnectFromServer()
    return achou

import sys
from contextlib import nullcontext

from simao.windows import criar_atalho, iniciar_com_windows


class Registro:
    HKEY_CURRENT_USER, KEY_SET_VALUE, REG_SZ = 1, 2, 1

    def __init__(self):
        self.valores = {}

    def OpenKey(self, *a):
        return nullcontext()

    def SetValueEx(self, chave, nome, _r, _t, valor):
        self.valores[nome] = valor

    def DeleteValue(self, chave, nome):
        if nome not in self.valores:
            raise FileNotFoundError
        del self.valores[nome]


def test_ligar_e_desligar():
    r = Registro()
    iniciar_com_windows(True, r"C:\a b\Simao.exe", r)
    assert r.valores == {"Simao": '"C:\\a b\\Simao.exe"'}
    iniciar_com_windows(False, "", r)
    iniciar_com_windows(False, "", r)
    assert r.valores == {}


def test_cria_atalho(tmp_path):
    atalho = criar_atalho(sys.executable, tmp_path)
    assert atalho.name == "Simão.lnk" and atalho.exists()

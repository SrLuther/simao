"""Acesso remoto pelo TailRemote: achar, instalar, ligar, desligar e dizer se está ligado.

Só o modo Tailscale é aceito, e ligar sempre passa pelo clique de confirmação na tela.
"""
import json
import os
import socket
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import requests

from . import cancelamento
from .arquivos import _baixar, baixar_lancamento

_REPO = "LewisOrton/tailremote"
_LANCAMENTO = f"https://api.github.com/repos/{_REPO}/releases/latest"
_ENDERECO = f"https://github.com/{_REPO}/releases/download/"
_NOME = "TailRemote-windows-x64-setup.exe"
_PORTA = 17581  # API local do TailRemote, fixa no código dele
_SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)

AVISO = (
    "O TailRemote é um programa de outra pessoa e dá CONTROLE TOTAL deste computador (tela, mouse, "
    "teclado, área de transferência e arquivos) a qualquer aparelho da sua rede Tailscale, inclusive "
    "de quem você compartilhou a máquina, sem pedir senha.\n\n"
    "Na instalação: DESMARQUE \"Permitir desbloqueio remoto e controle UAC\". Marcada (é o padrão), "
    "ela cria um serviço que liga o acesso remoto já na instalação e sempre que o computador iniciar, "
    "antes mesmo de você entrar no Windows. Mesmo desmarcada, depois de aberto ele pode voltar com o "
    "Windows: desative \"Iniciar com o Windows\" no painel dele.\n\n"
    "O Simão baixa do endereço oficial e confere o arquivo, o que não garante que o programa seja "
    "seguro. A instalação começa assim que o arquivo abrir. Instalar?")

_INSTALE_TAILSCALE = "Instale o Tailscale e entre na sua conta antes: só aceito o acesso remoto por ele."
_CONECTE = "O Tailscale não está conectado. Abra o Tailscale, conecte e peça de novo."
_CERTIFICADOS = ("Ative o MagicDNS e os certificados HTTPS no painel do Tailscale "
                 "(https://login.tailscale.com/admin/dns) e peça de novo.")
_REDE_LOCAL = ("A \"Rede direta\" do TailRemote está ligada: ele abriria o acesso pela rede local, sem "
               "criptografia na entrada. Desligue-a no painel do TailRemote e peça de novo.")
_SEM_CONFERIR = ("Não consegui conferir se o TailRemote abriria o acesso pela rede local, então não liguei. "
                 "Veja a \"Rede direta\" no painel dele.")


class ErroRemoto(Exception):
    pass


@dataclass
class Estado:
    ligado: bool
    endereco: str = ""
    rede_local: bool = False


def _do_registro() -> str | None:
    try:
        import winreg

        # só HKLM: quem escreve ali já é administrador
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\TailRemote") as chave:
            return str(winreg.QueryValueEx(chave, "InstallLocation")[0])
    except (ImportError, OSError):
        return None


def localizar(ambiente=os.environ, registro=_do_registro) -> Path | None:
    programas = ambiente.get("ProgramFiles")
    pastas = [registro(), programas and Path(programas, "TailRemote")]
    for pasta in filter(None, pastas):
        exe = Path(pasta, "TailRemote.exe")
        if exe.is_file():
            return exe
    return None


def _consultar_lancamento() -> dict:
    r = requests.get(_LANCAMENTO, headers={"User-Agent": "Simao/0.1"}, timeout=30)
    r.raise_for_status()
    return r.json()


def baixar_instalador(pasta: Path, consultar=_consultar_lancamento, baixar=_baixar) -> Path:
    return baixar_lancamento(pasta, consultar, baixar, "TailRemote", _NOME, _ENDERECO, falha=ErroRemoto)


def _porta_aberta() -> bool:
    try:
        socket.create_connection(("127.0.0.1", _PORTA), timeout=0.5).close()
        return True
    except OSError:
        return False


class Remoto:
    def __init__(self, executar=subprocess.run, porta=_porta_aberta, localizar=localizar, ambiente=os.environ,
                 confirmar=lambda: False, esperar=time.sleep):
        self.executar, self.porta, self.localizar, self.ambiente = executar, porta, localizar, ambiente
        self.confirmar = confirmar  # sem tela para perguntar, a resposta é não
        self.esperar = esperar

    def _rodar(self, exe: Path, *args: str, limite=90) -> str:
        """A saída do comando; nunca vai para a tela nem para registro, porque pode ter a senha direta."""
        try:
            r = self.executar([str(exe), *args], capture_output=True, stdin=subprocess.DEVNULL, text=True,
                              encoding="utf-8", errors="replace", timeout=limite, creationflags=_SEM_JANELA)
        except (OSError, subprocess.SubprocessError) as erro:
            raise ErroRemoto("O programa não respondeu.") from erro
        if r.returncode != 0:
            raise ErroRemoto("O programa devolveu erro.")
        return r.stdout or ""

    def problema_tailscale(self, certificados=True) -> str | None:
        programas = self.ambiente.get("ProgramFiles")
        exe = programas and Path(programas, "Tailscale", "tailscale.exe")
        if not exe or not exe.is_file():
            return _INSTALE_TAILSCALE
        try:
            dados = json.loads(self._rodar(exe, "status", "--json", limite=15))
            eu = dados.get("Self") or {}
            conectado = dados.get("BackendState") == "Running" and eu.get("DNSName") and eu.get("Online", True)
        except (ErroRemoto, ValueError, AttributeError):
            return _CONECTE
        if not conectado:
            return _CONECTE
        if certificados and not dados.get("CertDomains"):
            return _CERTIFICADOS
        return None

    def _rede_local_configurada(self) -> bool | None:
        """O que o TailRemote leria ao iniciar; None quando não dá para saber."""
        for variavel in ("ProgramData", "LOCALAPPDATA"):  # o segundo é o lugar antigo, que ele ainda lê
            base = self.ambiente.get(variavel)
            if not base:
                continue
            try:
                texto = Path(base, "TailRemote", "settings.json").read_text(encoding="utf-8-sig")
                if not texto:
                    continue
                rede = json.loads(texto).get("directNetwork")
            except FileNotFoundError:
                continue
            except (OSError, ValueError, AttributeError):
                return None
            # sem a opção gravada, com o Tailscale instalado, o padrão dele é desligada
            return isinstance(rede, dict) and rede.get("enabled") is True
        return False

    def _conferir(self):
        problema = self.problema_tailscale()
        if problema:
            raise ErroRemoto(problema)
        rede = self._rede_local_configurada()
        if rede is None:
            raise ErroRemoto(_SEM_CONFERIR)
        if rede:
            raise ErroRemoto(_REDE_LOCAL)

    @staticmethod
    def _ler(saida: str) -> Estado:
        campos = dict(linha.split(":", 1) for linha in saida.splitlines() if ":" in linha[:12])
        endereco = campos.get("URL", "").strip()
        return Estado(True, endereco if endereco.startswith("https://") else "",
                      campos.get("Direct", "").strip().startswith("enabled"))

    def ativo(self) -> bool:
        return self.porta()

    def consultar(self) -> Estado:
        if not self.porta():
            return Estado(False)
        exe = self.localizar()
        if exe:
            try:
                return self._ler(self._rodar(exe, "status", limite=60))
            except ErroRemoto:
                pass
        return Estado(True, rede_local=bool(self._rede_local_configurada()))

    def _parar(self, exe: Path):
        self._rodar(exe, "stop")
        for _ in range(10):
            if not self.porta():
                return
            self.esperar(0.5)
        raise ErroRemoto("O acesso continua ligado.")

    def _desistir(self, exe: Path, motivo: str):
        try:
            self._parar(exe)
        except ErroRemoto as erro:
            raise ErroRemoto(f"{motivo} ATENÇÃO: não consegui desligar. Feche o TailRemote pelo ícone "
                             "perto do relógio.") from erro
        raise ErroRemoto(motivo)

    def ligar(self) -> Estado | None:
        """None quando a pessoa não confirmou."""
        exe = self.localizar()
        if not exe:
            raise ErroRemoto("O TailRemote não está instalado. Dá para instalar em Configurações.")
        self._conferir()
        if not self.confirmar():
            return None
        self._conferir()  # a caixa pode ter ficado aberta um tempo
        cancelamento.conferir()  # quem pediu já desistiu: não liga
        try:
            estado = self._ler(self._rodar(exe, "start"))
        except ErroRemoto:
            self._desistir(exe, "Não consegui ligar o acesso remoto.")
        if estado.rede_local:
            self._desistir(exe, _REDE_LOCAL)
        if not estado.endereco:
            self._desistir(exe, f"O TailRemote não conseguiu o endereço seguro, então não liguei. {_CERTIFICADOS}")
        return estado

    def desligar(self) -> bool:
        """False quando já estava desligado."""
        if not self.porta():
            return False
        exe = self.localizar()
        if not exe:
            raise ErroRemoto("Não achei o programa. Feche o TailRemote pelo ícone perto do relógio.")
        try:
            self._parar(exe)
        except ErroRemoto as erro:
            raise ErroRemoto(f"Não consegui desligar: o acesso remoto continua ligado. Se o Windows pedir "
                             f"permissão de administrador, aceite. ({erro})") from erro
        return True

    @staticmethod
    def _descrever(estado: Estado, comeco: str) -> str:
        if estado.rede_local:
            comeco += " ATENÇÃO: a rede local também está aberta (\"Rede direta\"); desligue no TailRemote."
        if not estado.endereco:
            return f"{comeco} Não consegui ler o endereço; veja no painel do TailRemote."
        return f"{comeco} Abra no celular, com o Tailscale ligado: {estado.endereco}"

    def pedir(self, acao: str) -> str:
        """'ligar', 'desligar' ou 'estado', sempre com uma resposta para a pessoa."""
        try:
            if acao == "desligar":
                return ("Desliguei o acesso remoto." if self.desligar()
                        else "O acesso remoto já está desligado.")
            estado = self.consultar()
            if estado.ligado:
                return self._descrever(estado, "O acesso remoto está ligado.")
            if acao != "ligar":
                return "O acesso remoto está desligado."
            estado = self.ligar()
            if estado is None:
                return "Não liguei o acesso remoto: faltou a confirmação na tela."
            return self._descrever(estado, "Liguei o acesso remoto.")
        except ErroRemoto as erro:
            return str(erro)

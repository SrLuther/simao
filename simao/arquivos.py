"""Gerenciador de arquivos RustyFiles: achar, instalar e abrir pastas nele."""
import hashlib
import os
import subprocess
import unicodedata
from pathlib import Path

import requests

_REPO = "gelenmedya/rustyfiles"
_LANCAMENTO = f"https://api.github.com/repos/{_REPO}/releases/latest"
_ENDERECO = f"https://github.com/{_REPO}/releases/download/"
_NOME = "rustyfiles-win-Setup.exe"
_PASTAS = {"download": "Downloads", "documento": "Documents", "area de trabalho": "Desktop",
           "desktop": "Desktop", "imagens": "Pictures", "fotos": "Pictures", "musica": "Music",
           "video": "Videos"}
AVISO = ("O RustyFiles é um programa de outra pessoa, e o instalador ainda não é assinado. O Windows "
         "Defender pode marcá-lo como vírus; o projeto diz que é alarme falso, mas isso não foi "
         "verificado. O Simão baixa do endereço oficial e confere o arquivo, o que não garante que o "
         "programa seja seguro.\n\nA instalação começa assim que o arquivo abrir. Instalar?")


class ErroArquivos(Exception):
    pass


def localizar(ambiente=os.environ) -> Path | None:
    local = ambiente.get("LOCALAPPDATA")
    if not local:
        return None
    for partes in (("rustyfiles", "current"), ("rustyfiles",), ("Microsoft", "WindowsApps")):
        exe = Path(local, *partes, "rustyfiles.exe")
        if exe.exists():
            return exe
    return None


def _consultar() -> dict:
    r = requests.get(_LANCAMENTO, headers={"User-Agent": "Simao/0.1"}, timeout=30)
    r.raise_for_status()
    return r.json()


def _baixar(url: str) -> bytes:
    r = requests.get(url, headers={"User-Agent": "Simao/0.1"}, timeout=300)
    r.raise_for_status()
    return r.content


def baixar_lancamento(pasta: Path, consultar, baixar, programa: str, nome: str, endereco: str,
                      falha=ErroArquivos) -> Path:
    """O instalador do último lançamento no GitHub, conferido pelo SHA-256 publicado."""
    try:
        arquivo = next(a for a in consultar()["assets"] if a["name"] == nome)
        url, digest = arquivo["browser_download_url"], arquivo.get("digest") or ""
        if not url.startswith(endereco) or not digest.startswith("sha256:"):
            raise falha("O lançamento não tem como ser conferido. Não baixei nada.")
        conteudo = baixar(url)
    except (requests.RequestException, OSError, KeyError, StopIteration, ValueError) as erro:
        raise falha(f"Não consegui baixar o {programa}. Tente mais tarde.") from erro
    if hashlib.sha256(conteudo).hexdigest() != digest.removeprefix("sha256:"):
        raise falha("O arquivo baixado não confere com o publicado. Descartei.")
    caminho = Path(pasta) / nome
    try:
        caminho.write_bytes(conteudo)
        # marca de "veio da internet", para o Windows avisar como avisaria num download comum
        with open(f"{caminho}:Zone.Identifier", "w") as marca:
            marca.write("[ZoneTransfer]\nZoneId=3\n")
    except OSError as erro:
        raise falha("O Windows não deixou salvar o instalador (pode ser o antivírus).") from erro
    return caminho


def baixar_instalador(pasta: Path, consultar=_consultar, baixar=_baixar) -> Path:
    return baixar_lancamento(pasta, consultar, baixar, "RustyFiles", _NOME, _ENDERECO)


def _simples(texto: str) -> str:
    sem = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in sem if not unicodedata.combining(c))


def pasta_de(nome: str, casa: Path | None = None) -> Path | None:
    """Só devolve pastas que existem no computador; nunca arquivos nem caminhos de rede."""
    nome = nome.strip().strip('"')
    if len(nome) > 2 and nome[1:3] in (":\\", ":/"):
        return Path(nome) if Path(nome).is_dir() else None
    casa = casa or Path.home()
    for palavra, pasta in _PASTAS.items():
        if palavra in _simples(nome):
            for base in (casa, casa / "OneDrive"):
                if (base / pasta).is_dir():
                    return base / pasta
    return None


def abrir(pasta: Path, exe=None, executar=subprocess.Popen, explorador=None) -> None:
    if exe:
        executar([str(exe), str(pasta)])
    else:
        (explorador or os.startfile)(str(pasta))


def abrir_pelo_nome(nome: str) -> str:
    pasta = pasta_de(nome)
    if pasta is None:
        return "Não achei essa pasta no computador. Diga, por exemplo, Downloads ou Documentos."
    exe = localizar()
    try:
        abrir(pasta, exe)
    except OSError:
        return "O Windows não deixou abrir a pasta."
    onde = "no RustyFiles" if exe else "no Explorador de Arquivos"
    return f"Abri a pasta {pasta.name or pasta} {onde}."

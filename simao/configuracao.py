"""Configurações e arquivos do usuário em %APPDATA%\\Simao."""
import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path


@dataclass
class Config:
    nome_usuario: str = ""
    chave_nvidia: str = ""
    chave_gemini: str = ""
    provedor_preferido: str = "nvidia"
    modelos: dict = field(default_factory=dict)
    chamado_ligado: bool = False
    vocabulario: str = ""  # nomes e termos que o reconhecedor deve acertar
    transcritor: str = "computador"  # "computador" | "google" (botão Falar)
    interromper_falando: bool = False  # só funciona bem com fone
    iniciar_com_windows: bool = False
    memoria_ligada: bool = True
    tema: str = "claro"  # "claro" | "escuro"
    voz: str = "Microsoft Maria"  # reserva, quando a voz natural não está disponível
    voz_natural: str = "Puck"
    atalho_criado: bool = False
    cidade: str = ""  # vazio: descobrir pela internet


def homologacao() -> bool:
    """Versão em teste: dados separados e nada de mexer no início automático do Windows."""
    if os.environ.get("SIMAO_HOMOLOGACAO"):
        return True
    return bool(getattr(sys, "frozen", False)) and Path(sys.executable).with_name("HOMOLOGACAO").exists()


def _base() -> Path:
    return Path(os.environ.get("APPDATA") or Path.home())


def pasta_dados() -> Path:
    pasta = _base() / ("Simao-homologacao" if homologacao() else "Simao")
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def pasta_modelos() -> Path:
    """O reconhecimento de voz baixado é o mesmo para as duas versões: são centenas de MB."""
    return _base() / "Simao" / "modelos"


def preparar_homologacao() -> None:
    """Na primeira abertura, copia só as configurações (e as chaves); o original não é tocado."""
    if not homologacao():
        return
    original, copia = _base() / "Simao" / "config.json", pasta_dados() / "config.json"
    if copia.exists():
        return
    try:  # sem ler_json: ele renomearia o arquivo original se estivesse estragado
        dados = json.loads(original.read_text(encoding="utf-8"))
        dados.update(iniciar_com_windows=False, atalho_criado=True)
    except (OSError, ValueError, AttributeError):
        return
    gravar_json(copia, dados)


def ler_json(caminho: Path, padrao):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return padrao
    except (ValueError, OSError):
        os.replace(caminho, f"{caminho}.bak")
        return padrao


def gravar_json(caminho: Path, dados) -> None:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporario, caminho)


def carregar(pasta: Path | None = None) -> Config:
    dados = ler_json((pasta or pasta_dados()) / "config.json", {})
    if not isinstance(dados, dict):
        dados = {}
    nomes = {f.name for f in fields(Config)}
    return Config(**{k: v for k, v in dados.items() if k in nomes})


def salvar(config: Config, pasta: Path | None = None) -> None:
    gravar_json((pasta or pasta_dados()) / "config.json", asdict(config))

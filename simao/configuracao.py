"""Configurações e arquivos do usuário em %APPDATA%\\Simao."""
import json
import os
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


def pasta_dados() -> Path:
    pasta = Path(os.environ.get("APPDATA") or Path.home()) / "Simao"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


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

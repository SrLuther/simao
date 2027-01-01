"""O que o dono escolheu sobre aparência e som. Fica em visual.json."""
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from ..configuracao import gravar_json, ler_json
from .estados import ESTADOS

PERFIS = {"economico": "Econômico", "equilibrado": "Equilibrado", "imersivo": "Imersivo"}
_FPS = {"economico": 10, "equilibrado": 30, "imersivo": 60}
_COR = re.compile(r"#[0-9a-fA-F]{6}")
_FAIXAS = {"intensidade": (0.2, 1.0), "velocidade": (0.25, 3.0), "volume": (0.0, 1.0),
           "escala_texto": (80, 160), "opacidade": (0.3, 1.0)}


@dataclass
class Visual:
    perfil: str = "equilibrado"
    intensidade: float = 1.0
    velocidade: float = 1.0
    animacoes: bool = True
    movimento_reduzido: bool = False
    cores: dict = field(default_factory=dict)  # estado -> cor
    oled: bool = False
    contraste: bool = False
    escala_texto: int = 100
    sons: bool = True
    volume: float = 0.5
    sons_desligados: list = field(default_factory=lambda: ["escuta_inicio", "escuta_fim"])  # o microfone pegaria
    compacto_x: int = -1
    compacto_y: int = -1
    opacidade: float = 0.96

    @property
    def fps(self) -> int:
        return _FPS[self.perfil]

    @classmethod
    def carregar(cls, arquivo: Path):
        dados = ler_json(arquivo, {})
        padrao, p = cls(), cls()
        for f in fields(cls):
            valor = dados.get(f.name) if isinstance(dados, dict) else None
            base = getattr(padrao, f.name)
            tipos = (int, float) if isinstance(base, float) else type(base)
            if isinstance(valor, tipos) and isinstance(valor, bool) == isinstance(base, bool):
                setattr(p, f.name, valor)
        for nome, (menor, maior) in _FAIXAS.items():
            if not menor <= getattr(p, nome) <= maior:
                setattr(p, nome, getattr(padrao, nome))
        if p.perfil not in PERFIS:
            p.perfil = padrao.perfil
        p.cores = {k: v for k, v in p.cores.items() if k in ESTADOS and isinstance(v, str) and _COR.fullmatch(v)}
        p.sons_desligados = [s for s in p.sons_desligados if isinstance(s, str)]
        return p

    def salvar(self, arquivo: Path):
        gravar_json(arquivo, asdict(self))

    def restaurar(self):
        for f in fields(self):
            setattr(self, f.name, getattr(Visual(), f.name))

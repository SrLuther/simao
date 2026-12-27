"""Provedores de IA (Nvidia e Gemini) com troca automática."""
import base64
import logging
import re
from dataclasses import dataclass

import requests

from . import cancelamento
from .configuracao import Config

PROVEDORES = {
    "nvidia": {
        "nome": "Nvidia",
        "url": "https://integrate.api.nvidia.com/v1/chat/completions",
        # Testados com chave real em 22/12/2026; podem ser trocados em config.json ("modelos").
        "texto": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",  # rápido, conversa
        "pensador": "nvidia/nemotron-3-ultra-550b-a55b",  # perguntas pesadas
        "visao": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    },
    "gemini": {
        "nome": "Gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "texto": "gemini-flash-lite-latest",
        "pensador": "gemini-flash-latest",
        "visao": "gemini-flash-lite-latest",
    },
}


class ErroIA(Exception):
    pass


@dataclass
class Resposta:
    texto: str
    provedor: str


log = logging.getLogger(__name__)


def _motivo(status: int, corpo: str = "") -> str:
    if status in (401, 403) or (status == 400 and "api key" in corpo.lower()):
        return "chave recusada"
    if status == 404:
        return "modelo não encontrado"
    if status == 429:
        return "limite de uso atingido"
    return f"serviço com problema (erro {status})"


class ClienteIA:
    def __init__(self, config: Config, postar=requests.post):
        self.config = config
        self._postar = postar

    def _ordem(self) -> list[str]:
        preferido = self.config.provedor_preferido
        ordem = sorted(PROVEDORES, key=lambda p: p != preferido)
        return [p for p in ordem if getattr(self.config, f"chave_{p}").strip()]

    def perguntar(self, mensagens: list[dict], imagem_png: bytes | None = None,
                  pensar: bool = False) -> Resposta:
        ordem = self._ordem()
        if not ordem:
            raise ErroIA("Cadastre uma chave da Nvidia ou do Gemini nas configurações.")
        if imagem_png:
            mensagens = self._com_imagem(mensagens, imagem_png)
        falhas = []
        for provedor in ordem:
            cancelamento.conferir()
            dados = PROVEDORES[provedor]
            tipo = "visao" if imagem_png else "pensador" if pensar else "texto"
            modelo = self.config.modelos.get(provedor, {}).get(tipo) or dados[tipo]
            chave = getattr(self.config, f"chave_{provedor}").strip()
            try:
                r = self._postar(dados["url"], headers={"Authorization": f"Bearer {chave}"},
                                 json={"model": modelo, "messages": mensagens}, timeout=120 if pensar else 45)
                if r.status_code != 200:
                    falhas.append(f"{dados['nome']}: {_motivo(r.status_code, getattr(r, 'text', ''))}")
                    continue
                texto = r.json()["choices"][0]["message"]["content"] or ""
            except requests.Timeout:
                falhas.append(f"{dados['nome']}: demorou demais para responder")
                continue
            except requests.RequestException:
                falhas.append(f"{dados['nome']}: sem conexão (verifique a internet)")
                continue
            except (ValueError, KeyError, IndexError, TypeError):
                falhas.append(f"{dados['nome']}: resposta inesperada")
                continue
            texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
            if not texto:
                falhas.append(f"{dados['nome']}: resposta vazia")
                continue
            if falhas:
                log.warning("usei %s porque: %s", dados["nome"], "; ".join(falhas))
            return Resposta(texto, provedor)
        log.error("IA indisponível: %s", "; ".join(falhas))
        raise ErroIA("Não consegui falar com a inteligência artificial. " + "; ".join(falhas) + ".")

    @staticmethod
    def _com_imagem(mensagens, imagem_png):
        url = "data:image/png;base64," + base64.b64encode(imagem_png).decode()
        ultima = mensagens[-1]
        conteudo = [{"type": "text", "text": ultima["content"]},
                    {"type": "image_url", "image_url": {"url": url}}]
        return mensagens[:-1] + [{**ultima, "content": conteudo}]

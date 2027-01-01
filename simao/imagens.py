"""Gera imagem pela Cloudflare Workers AI, no plano gratuito (10.000 neurons por dia).

No plano Workers Free o pedido além da cota falha; no plano pago seria cobrado.
"""
import base64
import logging

import requests

from .ia import ErroIA

log = logging.getLogger(__name__)

MODELO = "@cf/black-forest-labs/flux-1-schnell"
_URL = "https://api.cloudflare.com/client/v4/accounts/{conta}/ai/run/" + MODELO
_ACABOU = "A cota gratuita de imagens de hoje acabou. Ela renova às 21:00 de Brasília."


def gerar(ia, pedido: str) -> bytes:
    """Devolve os bytes da imagem (JPEG)."""
    pedido = pedido.strip()[:2048]
    if not pedido:
        raise ErroIA("Escreva o que a imagem deve mostrar.")
    estado = ia.estado
    if "cloudflare" not in ia.configurados() or not estado.ativo("cloudflare"):
        raise ErroIA("Para criar imagens, cadastre e ligue a Cloudflare (chave e conta) em Configurações, "
                     "Motores de IA.")
    if estado.bloqueado_ate("cloudflare", MODELO):
        raise ErroIA(_ACABOU)
    estado.contar("cloudflare")
    try:
        r = ia._postar(_URL.format(conta=estado.conta("cloudflare")),
                       headers={"Authorization": f"Bearer {ia.chave('cloudflare')}"},
                       json={"prompt": pedido, "steps": 4}, timeout=90)
        if r.status_code == 429:
            estado.falha("cloudflare", MODELO, "cota")
            raise ErroIA(_ACABOU)
        if r.status_code != 200:
            log.warning("imagem: a Cloudflare respondeu %s", r.status_code)
            raise ErroIA(f"Não consegui gerar a imagem (erro {r.status_code} da Cloudflare).")
        return base64.b64decode(r.json()["result"]["image"], validate=True)
    except requests.RequestException:
        raise ErroIA("Não consegui gerar a imagem: sem resposta da Cloudflare. Verifique a internet.") from None
    except (ValueError, KeyError, TypeError):
        raise ErroIA("Não consegui gerar a imagem: a Cloudflare respondeu de um jeito inesperado.") from None

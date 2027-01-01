"""Etapa 2E: gerar imagem pela Cloudflare, o único meio gratuito confirmado."""
import base64

import pytest
import requests

from simao import imagens
from simao.ia import ErroIA
from tests.test_motores import Falsa, cliente, novo

JPEG = b"\xff\xd8\xff dados"


class Imagem(Falsa):
    def json(self):
        return {"result": {"image": base64.b64encode(JPEG).decode()}, "success": True}


def montar(resposta=None, conta=True):
    estado = novo()
    if conta:
        estado.guardar_chave("cloudflare", "cf-chave")
        estado.definir_conta("cloudflare", "abc123")
    chamadas = []

    def postar(url, headers, json, timeout):
        chamadas.append((url, headers, json))
        if isinstance(resposta, Exception):
            raise resposta
        return resposta or Imagem()

    return cliente(postar, estado), chamadas


def test_gera_com_a_chave_e_a_conta_da_cloudflare():
    ia, chamadas = montar()
    assert imagens.gerar(ia, "um gato preto") == JPEG
    url, cabecalho, corpo = chamadas[0]
    assert url.endswith("/accounts/abc123/ai/run/@cf/black-forest-labs/flux-1-schnell")
    assert cabecalho == {"Authorization": "Bearer cf-chave"} and corpo == {"prompt": "um gato preto", "steps": 4}


def test_sem_chave_ou_desligada_nada_sai_do_computador():
    for ia, chamadas in (montar(conta=False), montar()):
        if ia.configurados() and "cloudflare" in ia.configurados():
            ia.estado.ativar("cloudflare", False)
        with pytest.raises(ErroIA, match="Cloudflare"):
            imagens.gerar(ia, "x")
        assert chamadas == []


def test_cota_do_dia_acabada_avisa_e_nao_insiste():
    ia, chamadas = montar(Falsa(429))
    for _ in range(2):
        with pytest.raises(ErroIA, match="21:00"):
            imagens.gerar(ia, "x")
    assert len(chamadas) == 1


@pytest.mark.parametrize("resposta", [requests.Timeout(), Falsa(500), Falsa(200)])
def test_falha_vira_aviso_em_portugues(resposta):
    with pytest.raises(ErroIA, match="imagem"):
        imagens.gerar(montar(resposta)[0], "x")


def test_pedido_vazio_ou_longo_demais_e_tratado():
    ia, chamadas = montar()
    with pytest.raises(ErroIA):
        imagens.gerar(ia, "  ")
    imagens.gerar(ia, "a" * 5000)
    assert len(chamadas[0][2]["prompt"]) == 2048

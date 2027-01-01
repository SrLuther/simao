"""Confere se uma chave funciona, sem gastar cota que faça falta."""
import requests

from .ia import PROVEDORES
from .motores.catalogo import HOMOLOGADOS

_MODELOS_GEMINI = "https://generativelanguage.googleapis.com/v1beta/models"


def testar(provedor: str, chave: str, modelo: str = "", pegar=requests.get, postar=requests.post,
           conta: str = "") -> tuple[bool, str]:
    nome = PROVEDORES[provedor]["nome"]
    dados = HOMOLOGADOS[provedor]
    da, o, pelo = ("do", "O", "pelo") if provedor == "gemini" else ("da", "A", "pela")
    if provedor not in ("gemini", "nvidia"):
        da, o, pelo = "do provedor", "O provedor", "pelo provedor"
    chave = chave.strip()
    if not chave:
        return False, "Cole a chave primeiro."
    if len(chave.split()) > 1:
        return False, "A chave tem espaço no meio; copie de novo."
    if dados.conta and not conta:
        return False, "Informe o identificador da conta."
    modelo = modelo or PROVEDORES[provedor]["texto"]
    if not dados.gratuito(modelo):
        return False, "Esse modelo é pago; o Simão não o chama."
    try:
        if provedor == "gemini":  # só lista os modelos: não gasta cota
            r = pegar(_MODELOS_GEMINI, headers={"x-goog-api-key": chave}, timeout=15)
        else:  # a lista da Nvidia é pública; só uma pergunta de 1 palavra prova a chave
            r = postar(dados.url.format(conta=conta), headers={"Authorization": f"Bearer {chave}"},
                       json={"model": modelo, "max_tokens": 1,
                             "messages": [{"role": "user", "content": "oi"}]}, timeout=30)
    except requests.Timeout:
        return False, f"{o} {nome} demorou demais para responder. Tente de novo."
    except requests.RequestException:
        return False, "Sem resposta. Confira a internet."
    except (ValueError, UnicodeError):
        return False, "Essa chave tem caracteres inválidos; copie de novo."
    if r.status_code == 200:
        return True, f"Chave {da} {nome} funcionando."
    if r.status_code in (401, 403) or (r.status_code == 400 and "api key" in r.text.lower()):
        return False, f"Chave recusada {pelo} {nome}. Copie de novo ou crie outra."
    if r.status_code == 429:
        return False, f"{o} {nome} informou limite de uso atingido. Tente mais tarde."
    if r.status_code == 404:
        return False, "Não achei o modelo configurado; confira \"modelos\" no config.json."
    return False, f"{o} {nome} está com problema (erro {r.status_code}). Tente mais tarde."

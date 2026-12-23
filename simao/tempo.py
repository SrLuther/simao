"""Previsão de hoje e dos próximos dias (Open-Meteo, sem chave) e localização aproximada pela internet."""
import json
import re
from dataclasses import dataclass
from urllib.parse import quote_plus

import requests

from .fontes import ErroFonte, _baixar

LOCAL = "https://ipwho.is/?fields=success,city,latitude,longitude"
CIDADE = "https://geocoding-api.open-meteo.com/v1/search?count=1&language=pt&name={}"
PREVISAO = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&timezone=auto&forecast_days=7"
            "&current=temperature_2m,weather_code"
            "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code")


@dataclass
class Previsao:
    cidade: str
    agora: int
    maxima: int
    minima: int
    chuva: int
    descricao: str
    dia: int = 0  # 0 é hoje, 1 é amanhã


def _descricao(codigo: int) -> str:
    for limite, texto in ((0, "céu limpo"), (2, "poucas nuvens"), (3, "nublado"), (48, "neblina"),
                          (57, "garoa"), (67, "chuva"), (77, "neve"), (82, "pancadas de chuva"),
                          (86, "neve")):
        if codigo <= limite:
            return texto
    return "tempestade"


def dia_pedido(texto: str, sugerido=None) -> int:
    """De que dia a pessoa falou. O que ela disse vale mais que o palpite do modelo."""
    falado = texto.lower()
    if re.search(r"depois de amanh[ãa]", falado):
        return 2
    # o reconhecimento de voz costuma escrever "pra manhã" quando se diz "pra amanhã"
    if re.search(r"amanh[ãa]|\b(pra|para) manh[ãa]", falado):
        return 1
    try:
        return min(max(int(sugerido), 0), 6)
    except (TypeError, ValueError):
        return 0


def previsao(cidade: str = "", baixar=_baixar, dia: int = 0) -> Previsao:
    try:
        if cidade.strip():
            achados = json.loads(baixar(CIDADE.format(quote_plus(cidade.strip())))).get("results")
            if not achados:
                raise ErroFonte(f"Não achei a cidade {cidade}.")
            lugar, nome = achados[0], achados[0]["name"]
        else:
            lugar = json.loads(baixar(LOCAL))
            if not lugar.get("success"):
                raise ErroFonte("Não consegui descobrir a sua cidade. Informe nas configurações.")
            nome = lugar["city"]
        d = json.loads(baixar(PREVISAO.format(lugar["latitude"], lugar["longitude"])))
        diario = d["daily"]
        return Previsao(nome, round(d["current"]["temperature_2m"]),
                        round(diario["temperature_2m_max"][dia]), round(diario["temperature_2m_min"][dia]),
                        int(diario["precipitation_probability_max"][dia] or 0),
                        _descricao(diario["weather_code"][dia]), dia)
    except (OSError, requests.RequestException, ValueError, KeyError, TypeError, IndexError) as erro:
        raise ErroFonte("Não consegui buscar a previsão do tempo.") from erro


def frase(p: Previsao) -> str:
    quando = {0: "Hoje", 1: "Amanhã", 2: "Depois de amanhã"}.get(p.dia, f"Daqui a {p.dia} dias")
    inicio = f"{quando} em {p.cidade}: {p.descricao}, máxima de {p.maxima} graus e mínima de {p.minima}. "
    if p.dia:
        return inicio + f"A chance de chuva é de {p.chuva} por cento."
    return inicio + f"Agora faz {p.agora} graus, e a chance de chuva é de {p.chuva} por cento."

"""Previsão do dia (Open-Meteo, sem chave) e localização aproximada pela internet."""
import json
from dataclasses import dataclass
from urllib.parse import quote_plus

import requests

from .fontes import ErroFonte, _baixar

LOCAL = "https://ipwho.is/?fields=success,city,latitude,longitude"
CIDADE = "https://geocoding-api.open-meteo.com/v1/search?count=1&language=pt&name={}"
PREVISAO = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&timezone=auto&forecast_days=1"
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


def _descricao(codigo: int) -> str:
    for limite, texto in ((0, "céu limpo"), (2, "poucas nuvens"), (3, "nublado"), (48, "neblina"),
                          (57, "garoa"), (67, "chuva"), (77, "neve"), (82, "pancadas de chuva"),
                          (86, "neve")):
        if codigo <= limite:
            return texto
    return "tempestade"


def previsao(cidade: str = "", baixar=_baixar) -> Previsao:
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
        dia = d["daily"]
        return Previsao(nome, round(d["current"]["temperature_2m"]),
                        round(dia["temperature_2m_max"][0]), round(dia["temperature_2m_min"][0]),
                        int(dia["precipitation_probability_max"][0] or 0),
                        _descricao(dia["weather_code"][0]))
    except (OSError, requests.RequestException, ValueError, KeyError, TypeError, IndexError) as erro:
        raise ErroFonte("Não consegui buscar a previsão do tempo.") from erro


def frase(p: Previsao) -> str:
    return (f"Hoje em {p.cidade}: {p.descricao}, máxima de {p.maxima} graus e mínima de {p.minima}. "
            f"Agora faz {p.agora} graus, e a chance de chuva é de {p.chuva} por cento.")

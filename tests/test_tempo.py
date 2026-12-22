import json

import pytest

from simao.fontes import ErroFonte
from simao.tempo import frase, previsao

DIA = {"current": {"temperature_2m": 24.6, "weather_code": 2},
       "daily": {"temperature_2m_max": [29.4], "temperature_2m_min": [18.2],
                 "precipitation_probability_max": [40], "weather_code": [61]}}


def baixar_de(urls):
    def baixar(url):
        urls.append(url)
        if "ipwho" in url:
            return json.dumps({"success": True, "city": "Recife", "latitude": -8.05, "longitude": -34.9}).encode()
        if "geocoding" in url:
            achou = [] if "Xyz" in url else [{"name": "São Paulo", "latitude": -23.5, "longitude": -46.6}]
            return json.dumps({"results": achou}).encode()
        return json.dumps(DIA).encode()

    return baixar


def test_pela_localizacao():
    p = previsao(baixar=baixar_de([]))
    assert (p.cidade, p.agora, p.maxima, p.minima, p.chuva, p.descricao) == ("Recife", 25, 29, 18, 40, "chuva")


def test_cidade_informada_nao_usa_a_localizacao():
    urls = []
    assert previsao("São Paulo", baixar=baixar_de(urls)).cidade == "São Paulo"
    assert not any("ipwho" in u for u in urls)


def test_cidade_desconhecida():
    with pytest.raises(ErroFonte, match="Xyz"):
        previsao("Xyz", baixar=baixar_de([]))


def test_sem_internet():
    def baixar(url):
        raise OSError

    with pytest.raises(ErroFonte):
        previsao(baixar=baixar)


def test_frase():
    texto = frase(previsao(baixar=baixar_de([])))
    for parte in ("Recife", "25", "29", "18", "40"):
        assert parte in texto

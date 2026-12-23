"""Notícias (RSS) e Wikipédia."""
import calendar
import html
import json
import re
import time
from dataclasses import dataclass
from urllib.parse import quote, quote_plus

import feedparser
import requests

_LOCAL = "hl=pt-BR&gl=BR&ceid=BR:pt-419"
GOOGLE = f"https://news.google.com/rss?{_LOCAL}"
GOOGLE_BUSCA = "https://news.google.com/rss/search?q={}&" + _LOCAL
AGENCIA_BRASIL = "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"
WIKI_BUSCA = "https://pt.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=3&srsearch={}"
WIKI_RESUMO = "https://pt.wikipedia.org/api/rest_v1/page/summary/{}"


@dataclass
class Item:
    titulo: str
    link: str
    data: str
    trecho: str


class ErroFonte(Exception):
    pass


def previsao(cidade: str = "", dia: int = 0):
    from .tempo import previsao as buscar  # tempo.py usa este módulo

    return buscar(cidade, dia=dia)


def _baixar(url: str) -> bytes:
    r = requests.get(url, headers={"User-Agent": "Simao/0.1"}, timeout=15)
    r.raise_for_status()
    return r.content


def _limpar(texto: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", texto)).split())[:400]


def _ler_feed(conteudo: bytes) -> list[Item]:
    itens = []
    for e in feedparser.parse(conteudo).entries:
        data = e.get("published_parsed")
        itens.append(Item(_limpar(e.get("title", "")), e.get("link", ""),
                          time.strftime("%d/%m/%Y", time.localtime(calendar.timegm(data))) if data else "",
                          _limpar(e.get("summary", ""))))
    return [i for i in itens if i.titulo and i.link.startswith(("http://", "https://"))]


def noticias(termo: str = "", baixar=_baixar) -> list[Item]:
    urls = [GOOGLE_BUSCA.format(quote_plus(termo))] if termo else [GOOGLE, AGENCIA_BRASIL]
    listas, falhas = [], 0
    for url in urls:
        try:
            listas.append(_ler_feed(baixar(url)))
        except (OSError, requests.RequestException):
            falhas += 1
    if falhas == len(urls):
        raise ErroFonte("Não consegui buscar as notícias. Verifique a internet.")
    # intercala as fontes, para as duas aparecerem
    vistos, saida = set(), []
    for posicao in range(max((len(x) for x in listas), default=0)):
        for lista in listas:
            if posicao < len(lista) and lista[posicao].titulo.casefold() not in vistos:
                vistos.add(lista[posicao].titulo.casefold())
                saida.append(lista[posicao])
    return saida[:8]


def wikipedia(termo: str, baixar=_baixar) -> list[Item]:
    try:
        achados = json.loads(baixar(WIKI_BUSCA.format(quote_plus(termo))))["query"]["search"][:3]
        itens = []
        for achado in achados:
            titulo = quote(achado["title"].replace(" ", "_"), safe="")
            r = json.loads(baixar(WIKI_RESUMO.format(titulo)))
            itens.append(Item(r["title"], r["content_urls"]["desktop"]["page"], "",
                              _limpar(r.get("extract", ""))))
        return itens
    except (OSError, requests.RequestException, ValueError, KeyError) as erro:
        raise ErroFonte("Não consegui consultar a Wikipédia.") from erro

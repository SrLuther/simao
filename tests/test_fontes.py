import json
from pathlib import Path

import pytest

from simao.fontes import ErroFonte, noticias, wikipedia

FEED = (Path(__file__).parent / "dados" / "feed.xml").read_bytes()


def test_le_datas_links_e_nao_repete():
    itens = noticias(baixar=lambda url: FEED)
    assert [i.link for i in itens] == ["https://ex.com/1", "https://ex.com/2"]
    assert itens[0].data == "22/12/2026" and itens[1].data == ""
    assert itens[0].trecho == "Resumo um"


def test_um_feed_falhando_nao_derruba_o_outro():
    def baixar(url):
        if "google" in url:
            raise OSError("fora")
        return FEED

    assert len(noticias(baixar=baixar)) == 2


def test_todos_falhando():
    def baixar(url):
        raise OSError("fora")

    with pytest.raises(ErroFonte):
        noticias(baixar=baixar)


def test_termo_vai_codificado():
    urls = []
    noticias("eleição no Brasil", baixar=lambda u: urls.append(u) or FEED)
    assert len(urls) == 1 and "q=elei%C3%A7%C3%A3o+no+Brasil" in urls[0]


def test_wikipedia():
    def baixar(url):
        if "api.php" in url:
            return json.dumps({"query": {"search": [{"title": "Gato preto"}]}}).encode()
        assert url.endswith("/page/summary/Gato_preto")
        return json.dumps({"title": "Gato preto", "extract": "Um gato.",
                           "content_urls": {"desktop": {"page": "https://pt.wikipedia.org/wiki/Gato_preto"}}}).encode()

    (item,) = wikipedia("gato", baixar=baixar)
    assert (item.titulo, item.trecho, item.data) == ("Gato preto", "Um gato.", "")


def test_wikipedia_fora_do_ar():
    def baixar(url):
        raise OSError("fora")

    with pytest.raises(ErroFonte):
        wikipedia("gato", baixar=baixar)

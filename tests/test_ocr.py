"""Etapa 2B.3: leitura de texto com o OCR do próprio Windows (a imagem só passa pela memória)."""
import base64
import re
from pathlib import Path

import pytest

from simao import ocr


# desenhada uma vez, com tela: o Qt fora da tela dos testes não tem fontes
IMAGEM = Path(__file__).parent / "dados" / "texto_ocr.png"


class Processo:
    def __init__(self, saida="", codigo=0):
        self.chamada, self.saida, self.codigo = None, saida, codigo

    def __call__(self, argumentos, **opcoes):
        self.chamada = (argumentos, opcoes)
        return type("R", (), {"stdout": self.saida, "returncode": self.codigo, "stderr": b""})()


def test_a_imagem_vai_pela_entrada_e_nao_por_arquivo():
    processo = Processo(saida=b'{"texto": "b2xh"}')
    assert ocr.reconhecer(b"imagem", "pt-BR", rodar=processo) == "ola"
    argumentos, opcoes = processo.chamada
    assert opcoes["input"] == b"aW1hZ2Vt" and opcoes["timeout"] > 0
    assert not any("imagem" in a for a in argumentos)


@pytest.mark.parametrize("idioma", ["pt-BR'; rm x", "", "a b"])
def test_idioma_estranho_nem_chega_ao_powershell(idioma):
    processo = Processo()
    with pytest.raises(ocr.ErroOCR):
        ocr.reconhecer(b"x", idioma, rodar=processo)
    assert processo.chamada is None


@pytest.mark.parametrize("processo", [Processo(codigo=1), Processo(saida=b"lixo"),
                                      Processo(saida=b'{"erro": "sem_idioma"}')])
def test_falha_vira_erro_com_frase_para_o_dono(processo):
    with pytest.raises(ocr.ErroOCR) as erro:
        ocr.reconhecer(b"x", "pt-BR", rodar=processo)
    assert str(erro.value).strip()


def test_le_texto_de_verdade_com_o_ocr_do_windows():
    idiomas = ocr.idiomas()
    if not idiomas:
        pytest.skip("este Windows não tem leitura de texto instalada")
    lido = ocr.reconhecer(IMAGEM.read_bytes(), idiomas[0])
    assert "tribe" in lido.lower() and "river" in lido.lower()


# instalar o pacote de leitura (o Windows pede a confirmação de administrador; aqui nada é instalado)

@pytest.mark.parametrize("idioma", ["xx-XX", "ru-RU'; rm x", "", "ru"])
def test_so_instala_idioma_da_lista(idioma):
    processo = Processo()
    with pytest.raises(ocr.ErroOCR):
        ocr.instalar(idioma, rodar=processo)
    assert processo.chamada is None


def test_instalacao_pede_elevacao_e_leva_o_idioma():
    processo = Processo()
    ocr.instalar("ru-RU", rodar=processo)
    argumentos, opcoes = processo.chamada
    fora = base64.b64decode(argumentos[-1]).decode("utf-16-le")
    assert "-Verb RunAs" in fora and opcoes["timeout"] >= 600
    dentro = base64.b64decode(re.search(r"'-EncodedCommand',\s*'([^']+)'", fora)[1]).decode("utf-16-le")
    assert "Language.OCR~~~ru-RU~" in dentro and "Add-WindowsCapability" in dentro


@pytest.mark.parametrize("codigo, frase", [(1223, "cancel"), (2, "não oferece"), (1, "não consegui")])
def test_cada_desfecho_da_instalacao_tem_sua_frase(codigo, frase):
    with pytest.raises(ocr.ErroOCR, match=f"(?i){frase}"):
        ocr.instalar("ru-RU", rodar=Processo(codigo=codigo))

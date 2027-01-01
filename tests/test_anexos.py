"""Leitura de anexos: cada formato, os limites e as recusas. As amostras são montadas em tmp_path."""
import dataclasses
import io
import logging
import zipfile

import pytest
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QColor, QImage

from simao import anexos
from simao.anexos import Anexo, ErroAnexo, ler

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
P = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
     'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"')
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def _gravar(pasta, nome, dados: bytes):
    caminho = pasta / nome
    caminho.write_bytes(dados)
    return caminho


def _zip(pasta, nome, partes: dict):
    caminho = pasta / nome
    with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as z:
        for parte, conteudo in partes.items():
            z.writestr(parte, conteudo)
    return caminho


def _rels(alvos: dict) -> str:
    itens = "".join(f'<Relationship Id="{i}" Target="{alvo}"/>' for i, alvo in alvos.items())
    ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    return f'<Relationships xmlns="{ns}">{itens}</Relationships>'


def _pdf(texto: str) -> bytes:
    """Um PDF mínimo de uma página, escrito à mão."""
    fluxo = f"BT /F1 12 Tf 72 720 Td ({texto}) Tj ET".encode("latin-1")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(fluxo), fluxo),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    saida, posicoes = b"%PDF-1.4\n", []
    for n, corpo in enumerate(objetos, 1):
        posicoes.append(len(saida))
        saida += b"%d 0 obj\n%s\nendobj\n" % (n, corpo)
    xref = len(saida)
    saida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    saida += b"".join(b"%010d 00000 n \n" % p for p in posicoes)
    return saida + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, xref)


def _docx(pasta, corpo: str, nome="carta.docx", prologo=""):
    return _zip(pasta, nome, {"word/document.xml": f"{prologo}<w:document {W}><w:body>{corpo}</w:body></w:document>"})


def _paragrafo(texto: str) -> str:
    return f"<w:p><w:r><w:t>{texto}</w:t></w:r></w:p>"


def _imagem(pasta, nome, largura, altura):
    figura = QImage(largura, altura, QImage.Format.Format_RGB32)
    figura.fill(QColor("red"))
    dados = QByteArray()
    saida = QBuffer(dados)
    saida.open(QIODevice.OpenModeFlag.WriteOnly)
    assert figura.save(saida, nome.rsplit(".", 1)[1].upper())
    return _gravar(pasta, nome, bytes(dados))


def test_anexo_e_imutavel():
    anexo = Anexo("a.txt", "texto")
    assert (anexo.texto, anexo.imagem_png, anexo.aviso) == ("", None, "")
    with pytest.raises(dataclasses.FrozenInstanceError):
        anexo.nome = "b"


def test_pdf_com_texto(tmp_path):
    anexo = ler(_gravar(tmp_path, "nota.PDF", _pdf("Ola do PDF")))
    assert (anexo.nome, anexo.tipo, anexo.aviso) == ("nota.PDF", "texto", "")
    assert "Ola do PDF" in anexo.texto


def test_pdf_digitalizado_explica(tmp_path):
    with pytest.raises(ErroAnexo, match="digitalizado"):
        ler(_gravar(tmp_path, "foto.pdf", _pdf("")))


def test_pdf_com_senha(tmp_path):
    from pypdf import PdfWriter

    escritor = PdfWriter(clone_from=io.BytesIO(_pdf("segredo")))
    escritor.encrypt("123", algorithm="RC4-128")
    saida = io.BytesIO()
    escritor.write(saida)
    with pytest.raises(ErroAnexo, match="senha"):
        ler(_gravar(tmp_path, "fechado.pdf", saida.getvalue()))


def test_docx(tmp_path):
    corpo = ('<w:p><w:pPr><w:tabs><w:tab w:pos="1"/></w:tabs></w:pPr><w:r><w:t>Prezado</w:t></w:r>'
             '<w:r><w:tab/><w:t>senhor</w:t><w:br/><w:t>João</w:t></w:r></w:p>'
             f'<w:tbl><w:tr><w:tc>{_paragrafo("célula")}</w:tc></w:tr></w:tbl>')
    anexo = ler(str(_docx(tmp_path, corpo)))
    assert anexo.tipo == "texto"
    assert anexo.texto == "Prezado\tsenhor\nJoão\ncélula"


def test_xlsx_com_textos_compartilhados_e_nome_das_abas(tmp_path):
    livro = (f'<workbook {S} {R}><sheets><sheet name="Vendas" sheetId="1" r:id="rId2"/>'
             '<sheet name="Resumo" sheetId="2" r:id="rId1"/></sheets></workbook>')
    compartilhados = f'<sst {S}><si><t>Produto</t></si><si><r><t>Ca</t></r><r><t>fé</t></r></si></sst>'
    vendas = (f'<worksheet {S}><sheetData><row><c r="A1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c></row>'
              '<row><c r="A2"><v>12.5</v></c><c r="B2" t="inlineStr"><is><t>direto</t></is></c>'
              '<c r="C2" t="b"><v>1</v></c><c r="D2" s="1"/></row></sheetData></worksheet>')
    resumo = f'<worksheet {S}><sheetData><row><c r="A1" t="str"><f>A2</f><v>total</v></c></row></sheetData></worksheet>'
    anexo = ler(_zip(tmp_path, "contas.xlsx", {
        "xl/workbook.xml": livro,
        "xl/_rels/workbook.xml.rels": _rels({"rId1": "/xl/worksheets/sheet1.xml", "rId2": "worksheets/sheet2.xml"}),
        "xl/sharedStrings.xml": compartilhados,
        "xl/worksheets/sheet1.xml": resumo,
        "xl/worksheets/sheet2.xml": vendas,
    }))
    assert anexo.texto == "## Planilha: Vendas\nProduto\t\tCafé\n12.5\tdireto\tVERDADEIRO\n\n## Planilha: Resumo\ntotal"


def test_pptx_na_ordem_da_apresentacao(tmp_path):
    def slide(*linhas):
        corpo = "".join(f"<a:p><a:r><a:t>{linha}</a:t></a:r></a:p>" for linha in linhas)
        return f"<p:sld {P}>{corpo}</p:sld>"

    apresentacao = (f'<p:presentation {P} {R}><p:sldIdLst><p:sldId id="256" r:id="rId9"/>'
                    '<p:sldId id="257" r:id="rId3"/></p:sldIdLst></p:presentation>')
    anexo = ler(_zip(tmp_path, "aula.pptx", {
        "ppt/presentation.xml": apresentacao,
        "ppt/_rels/presentation.xml.rels": _rels({"rId3": "slides/slide1.xml", "rId9": "slides/slide2.xml"}),
        "ppt/slides/slide1.xml": slide("fim"),
        "ppt/slides/slide2.xml": slide("Começo", "tópico"),
    }))
    assert anexo.texto == "## Slide 1\nComeço\ntópico\n\n## Slide 2\nfim"


@pytest.mark.parametrize("nome", ["a.txt", "a.md", "a.csv", "a.json", "a.log", "a.py", "a.js", "a.ts",
                                  "a.html", "a.css", "a.sql", "a.cs", "a.java"])
def test_texto_e_codigo(tmp_path, nome):
    anexo = ler(_gravar(tmp_path, nome, "ação\r\nfim\n".encode("utf-8-sig")))
    assert (anexo.tipo, anexo.texto) == ("texto", "ação\nfim")


@pytest.mark.parametrize("codificacao", ["cp1252", "utf-16"])
def test_texto_em_outras_codificacoes_do_windows(tmp_path, codificacao):
    assert ler(_gravar(tmp_path, "a.txt", "ação".encode(codificacao))).texto == "ação"


@pytest.mark.parametrize("dados", [b"MZ\x90\x00\x03\x00", b"abc\x81\x8d\x8f", b"\x01\x02\x03\x04abc"])
def test_binario_disfarcado_de_texto(tmp_path, dados):
    with pytest.raises(ErroAnexo, match="binário"):
        ler(_gravar(tmp_path, "a.txt", dados))


@pytest.mark.parametrize("nome", ["f.png", "f.jpg", "f.jpeg", "f.bmp", "f.webp"])
def test_imagem_grande_e_reduzida(app, tmp_path, nome):
    anexo = ler(_imagem(tmp_path, nome, 3200, 800))
    assert (anexo.tipo, anexo.texto) == ("imagem", "")
    assert anexo.imagem_png.startswith(b"\x89PNG")
    figura = QImage.fromData(anexo.imagem_png)
    assert (figura.width(), figura.height()) == (1600, 400)


def test_imagem_pequena_fica_como_esta(app, tmp_path):
    figura = QImage.fromData(ler(_imagem(tmp_path, "f.png", 30, 20)).imagem_png)
    assert (figura.width(), figura.height()) == (30, 20)


def test_gif(app, tmp_path):
    um_pixel = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff"
                b",\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")
    assert ler(_gravar(tmp_path, "f.gif", um_pixel)).imagem_png.startswith(b"\x89PNG")


@pytest.mark.parametrize("nome", ["x.pdf", "x.docx", "x.xlsx", "x.pptx", "x.png"])
def test_arquivo_corrompido(app, tmp_path, nome):
    with pytest.raises(ErroAnexo):
        ler(_gravar(tmp_path, nome, b"isto nao presta \x00\x01"))


@pytest.mark.parametrize("nome", ["x.docx", "x.xlsx", "x.pptx"])
def test_zip_sem_as_partes_esperadas(tmp_path, nome):
    with pytest.raises(ErroAnexo):
        ler(_zip(tmp_path, nome, {"outra.txt": "nada"}))


@pytest.mark.parametrize("codificacao", ["utf-8", "utf-16"])
def test_doctype_e_recusado(tmp_path, codificacao):
    xml = f'<!DOCTYPE d [<!ENTITY x "expandido">]><w:document {W}><w:body>{_paragrafo("&x;")}</w:body></w:document>'
    with pytest.raises(ErroAnexo, match="DOCTYPE"):
        ler(_zip(tmp_path, "x.docx", {"word/document.xml": xml.encode(codificacao)}))


def test_bomba_de_descompressao(tmp_path, monkeypatch):
    monkeypatch.setattr(anexos, "MAX_DESCOMPACTADO", 1000)
    with pytest.raises(ErroAnexo, match="descompactado"):
        ler(_docx(tmp_path, _paragrafo("a" * 5000)))


def test_arquivo_grande_demais(tmp_path, monkeypatch):
    assert anexos.MAX_BYTES == 20 * 1024 * 1024
    monkeypatch.setattr(anexos, "MAX_BYTES", 10)
    with pytest.raises(ErroAnexo, match="grande"):
        ler(_gravar(tmp_path, "a.txt", b"x" * 11))


def test_texto_longo_e_cortado_com_aviso(tmp_path):
    anexo = ler(_gravar(tmp_path, "a.txt", b"x" * 40001))
    assert len(anexo.texto) == 40000
    assert "40.000" in anexo.aviso
    assert ler(_gravar(tmp_path, "b.txt", b"x" * 40000)).aviso == ""


@pytest.mark.parametrize("nome, dados", [("v.txt", b"  \n"), ("v.docx", None)])
def test_sem_texto(tmp_path, nome, dados):
    caminho = _docx(tmp_path, "<w:p/>", nome) if dados is None else _gravar(tmp_path, nome, dados)
    with pytest.raises(ErroAnexo, match="texto"):
        ler(caminho)


def test_arquivo_que_nao_existe(tmp_path):
    with pytest.raises(ErroAnexo, match="Não encontrei"):
        ler(tmp_path / "sumiu.txt")


def test_pasta_no_lugar_de_arquivo(tmp_path):
    (tmp_path / "pasta.txt").mkdir()
    with pytest.raises(ErroAnexo):
        ler(tmp_path / "pasta.txt")


@pytest.mark.parametrize("nome", ["a.exe", "a.doc", "semextensao"])
def test_tipo_nao_suportado(tmp_path, nome):
    with pytest.raises(ErroAnexo, match="tipo"):
        ler(_gravar(tmp_path, nome, b"abc"))


def test_nada_do_conteudo_vai_para_o_registro(tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    ler(_gravar(tmp_path, "a.pdf", _pdf("conteudo sigiloso")))
    with pytest.raises(ErroAnexo):
        ler(_gravar(tmp_path, "b.pdf", b"%PDF-1.4\nconteudo sigiloso"))
    assert "sigiloso" not in caplog.text


def test_filtro_cobre_todos_os_tipos():
    primeiro = anexos.FILTRO.split(";;")[0]
    for extensao in ("pdf", "docx", "xlsx", "pptx", "txt", "py", "java", "png", "jpg", "jpeg", "bmp", "webp", "gif"):
        assert f"*.{extensao} " in primeiro or f"*.{extensao})" in primeiro

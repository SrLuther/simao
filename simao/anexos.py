"""Arquivos que o dono anexa: vira texto ou imagem. Nada é gravado nem vai para o registro.

Os do Office são zips com XML, lidos com o que já vem no Python.
"""
import io
import logging
import posixpath
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree
from xml.parsers import expat

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QImageReader

MAX_BYTES = 20 * 1024 * 1024
MAX_DESCOMPACTADO = 100 * 1024 * 1024
MAX_TEXTO = 40000
MAX_LADO = 1600

_DOCUMENTOS = (".pdf", ".docx", ".xlsx", ".pptx")
_IMAGENS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif")
_TEXTOS = (".txt", ".md", ".csv", ".json", ".log", ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".htm", ".css",
           ".scss", ".sql", ".cs", ".java", ".c", ".h", ".cpp", ".hpp", ".go", ".rs", ".php", ".rb", ".kt",
           ".swift", ".lua", ".r", ".dart", ".pas", ".vue", ".xml", ".yml", ".yaml", ".toml", ".ini", ".cfg",
           ".bat", ".ps1", ".sh")

FILTRO = ";;".join(
    f"{rotulo} ({' '.join('*' + e for e in extensoes)})"
    for rotulo, extensoes in (("Arquivos suportados", _DOCUMENTOS + _IMAGENS + _TEXTOS), ("Documentos", _DOCUMENTOS),
                              ("Imagens", _IMAGENS), ("Texto e código", _TEXTOS))
)

# controles que texto de verdade não tem (ficam de fora tab, quebras de linha, página e o ESC das cores)
_CONTROLE = re.compile(r"[\x00-\x08\x0e-\x1a\x1c-\x1f]")

# o pypdf cita trechos do arquivo nos avisos dele; isso não pode chegar ao registro
logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)


class ErroAnexo(Exception):
    pass


@dataclass(frozen=True)
class Anexo:
    nome: str
    tipo: str  # "texto" ou "imagem"
    texto: str = ""
    imagem_png: bytes | None = None
    aviso: str = ""


def _abrir_zip(dados: bytes) -> zipfile.ZipFile:
    z = zipfile.ZipFile(io.BytesIO(dados))
    if sum(parte.file_size for parte in z.infolist()) > MAX_DESCOMPACTADO:
        raise ErroAnexo("O arquivo é grande demais depois de descompactado. Não vou abrir.")
    return z


def _recusar_doctype(*_):
    raise ErroAnexo("O arquivo traz uma declaração DOCTYPE, que documentos normais não têm. Não vou abrir.")


def _xml(z: zipfile.ZipFile, parte: str):
    dados = z.read(parte)
    conferencia = expat.ParserCreate()  # entende qualquer codificação, ao contrário de procurar os bytes
    conferencia.StartDoctypeDeclHandler = _recusar_doctype
    conferencia.Parse(dados, True)
    return ElementTree.fromstring(dados)


def _local(elemento) -> str:
    return elemento.tag.rsplit("}", 1)[-1]


def _todos(elemento, nome: str):
    return (e for e in elemento.iter() if _local(e) == nome)


def _atributo_r(elemento) -> str:
    """O r:id, que aponta para outra parte do documento."""
    return next((v for k, v in elemento.attrib.items() if k.endswith("relationships}id")), "")


def _relacoes(z: zipfile.ZipFile, parte: str) -> dict:
    pasta, nome = posixpath.split(parte)
    return {
        r.get("Id"): posixpath.normpath(posixpath.join(pasta, r.get("Target"))).lstrip("/")
        for r in _xml(z, f"{pasta}/_rels/{nome}.rels")
    }


def _docx(z):
    saida = []

    def andar(elemento, pai=""):
        nome = _local(elemento)
        if nome == "Fallback":  # repete o conteúdo das caixas de texto
            return
        if nome == "p":
            saida.append("\n")
        elif pai == "r" and nome == "t":
            saida.append(elemento.text or "")
        elif pai == "r" and nome in ("tab", "br", "cr"):
            saida.append("\t" if nome == "tab" else "\n")
        for filho in elemento:
            andar(filho, nome)

    andar(_xml(z, "word/document.xml"))
    yield "".join(saida)


def _coluna(referencia: str) -> int:
    numero = 0
    for letra in referencia.rstrip("0123456789"):
        numero = numero * 26 + ord(letra) - ord("A") + 1
    return numero - 1


def _celula(c, compartilhados) -> str:
    tipo = c.get("t")
    if tipo == "inlineStr":
        return "".join(t.text or "" for t in _todos(c, "t"))
    valor = next((v.text or "" for v in _todos(c, "v")), "")
    if not valor:
        return ""
    if tipo == "s":
        return compartilhados[int(valor)]
    if tipo == "b":
        return "VERDADEIRO" if valor == "1" else "FALSO"
    return valor


def _xlsx(z):
    compartilhados = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in _todos(_xml(z, "xl/sharedStrings.xml"), "si"):
            # rPh é a pronúncia (japonês), não faz parte da célula
            trechos = [t for filho in si if _local(filho) != "rPh" for t in _todos(filho, "t")]
            compartilhados.append("".join(t.text or "" for t in trechos))
    relacoes = _relacoes(z, "xl/workbook.xml")
    for aba in _todos(_xml(z, "xl/workbook.xml"), "sheet"):
        linhas = [f"## Planilha: {aba.get('name')}"]
        for linha in _todos(_xml(z, relacoes[_atributo_r(aba)]), "row"):
            celulas = []
            for c in _todos(linha, "c"):
                texto = _celula(c, compartilhados)
                if texto:
                    coluna = _coluna(c.get("r", "")) if c.get("r") else len(celulas)
                    celulas.extend([""] * (coluna - len(celulas)))
                    celulas.append(texto)
            if celulas:
                linhas.append("\t".join(celulas))
        yield "\n".join(linhas)


def _pptx(z):
    relacoes = _relacoes(z, "ppt/presentation.xml")
    slides = _todos(_xml(z, "ppt/presentation.xml"), "sldId")
    for numero, slide in enumerate(slides, 1):
        linhas = [f"## Slide {numero}"]
        for paragrafo in _todos(_xml(z, relacoes[_atributo_r(slide)]), "p"):
            linha = "".join(t.text or "" for t in _todos(paragrafo, "t"))
            if linha:
                linhas.append(linha)
        yield "\n".join(linhas)


def _pdf(dados: bytes):
    from pypdf import PdfReader

    leitor = PdfReader(io.BytesIO(dados))
    if leitor.is_encrypted:
        raise ErroAnexo("Esse PDF é protegido por senha. Salve uma cópia sem senha e anexe de novo.")
    vazio = True
    for pagina in leitor.pages:
        texto = (pagina.extract_text() or "").strip()
        if texto:
            vazio = False
            yield texto
    if vazio:
        raise ErroAnexo("Esse PDF não tem texto: parece digitalizado (só imagem das páginas). "
                        "Anexe um print da página como imagem.")


def _texto_puro(dados: bytes):
    binario = ErroAnexo("Esse arquivo parece binário, não é texto.")
    try:
        if dados.startswith((b"\xff\xfe", b"\xfe\xff")):  # o "Unicode" do Windows
            texto = dados.decode("utf-16")
        else:
            try:
                texto = dados.decode("utf-8-sig")
            except UnicodeDecodeError:
                texto = dados.decode("cp1252")
    except UnicodeDecodeError:
        raise binario from None
    if _CONTROLE.search(texto):
        raise binario
    yield texto.replace("\r\n", "\n")


def _juntar(pedacos) -> tuple[str, str]:
    """Junta até passar do limite; o resto do arquivo nem é lido."""
    partes, tamanho = [], 0
    for pedaco in pedacos:
        partes.append(pedaco.strip())
        tamanho += len(partes[-1]) + 2
        if tamanho > MAX_TEXTO + 2:
            break
    texto = "\n\n".join(partes).strip()
    if len(texto) <= MAX_TEXTO:
        return texto, ""
    limite = f"{MAX_TEXTO:,}".replace(",", ".")
    return texto[:MAX_TEXTO], f"O arquivo é longo: só os primeiros {limite} caracteres foram lidos."


def _png(dados: bytes) -> bytes:
    origem = QBuffer()
    origem.setData(QByteArray(dados))
    origem.open(QIODevice.OpenModeFlag.ReadOnly)
    leitor = QImageReader(origem)
    leitor.setAutoTransform(True)  # foto de celular vem deitada, com a rotação anotada
    figura = leitor.read()  # o Qt recusa sozinho imagem com pixels demais
    if figura.isNull():
        raise ErroAnexo("Não consegui abrir essa imagem. Ela pode estar corrompida ou ser grande demais.")
    if max(figura.width(), figura.height()) > MAX_LADO:
        figura = figura.scaled(MAX_LADO, MAX_LADO, Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
    bytes_png = QByteArray()
    destino = QBuffer(bytes_png)
    destino.open(QIODevice.OpenModeFlag.WriteOnly)
    if not figura.save(destino, "PNG"):
        raise ErroAnexo("Não consegui converter essa imagem.")
    return bytes(bytes_png)


def _carregar(caminho: Path) -> bytes:
    try:
        with caminho.open("rb") as arquivo:
            dados = arquivo.read(MAX_BYTES + 1)
    except FileNotFoundError:
        raise ErroAnexo("Não encontrei esse arquivo.") from None
    except (OSError, ValueError):
        raise ErroAnexo("Não consegui abrir o arquivo. Ele pode estar em uso ou sem permissão.") from None
    if len(dados) > MAX_BYTES:
        raise ErroAnexo(f"O arquivo é grande demais: o limite é {MAX_BYTES // (1024 * 1024)} MB.")
    return dados


def ler(caminho) -> Anexo:
    caminho = Path(caminho)
    extensao = caminho.suffix.lower()
    if extensao not in _DOCUMENTOS + _IMAGENS + _TEXTOS:
        raise ErroAnexo("Não sei ler esse tipo de arquivo. Aceito PDF, Word, Excel, PowerPoint, texto, "
                        "código e imagem.")
    dados = _carregar(caminho)
    try:
        if extensao in _IMAGENS:
            return Anexo(caminho.name, "imagem", imagem_png=_png(dados))
        if extensao == ".pdf":
            texto, aviso = _juntar(_pdf(dados))
        elif extensao in _TEXTOS:
            texto, aviso = _juntar(_texto_puro(dados))
        else:
            with _abrir_zip(dados) as z:
                texto, aviso = _juntar({".docx": _docx, ".xlsx": _xlsx, ".pptx": _pptx}[extensao](z))
    except ErroAnexo:
        raise
    except Exception:  # arquivo estragado quebra o leitor de mil jeitos; a causa citaria o conteúdo
        raise ErroAnexo("Não consegui ler o arquivo. Ele parece corrompido ou não é do tipo que o nome diz.") from None
    if not texto:
        raise ErroAnexo("Não achei nenhum texto nesse arquivo.")
    return Anexo(caminho.name, "texto", texto=texto, aviso=aviso)

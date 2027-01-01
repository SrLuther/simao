import re

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QTextDocument
from PySide6.QtWidgets import QLabel

from simao.fontes import Item
from simao.ui.historico import Historico

CODIGO = 'def f(x):\n    if x < 1 and x > -1:\n\treturn "<b>&amp;</b>"   # **não** é negrito\n\n    return  x'
RESPOSTA = f"Veja:\n```python\n{CODIGO}\n```\nFim."


def balao(historico, texto, **kwargs) -> QLabel:
    historico.acrescentar("Simão", texto, **kwargs)
    return historico.findChildren(QLabel)[-1]


def visivel(rotulo) -> str:
    documento = QTextDocument()
    documento.setHtml(rotulo.text())
    return documento.toPlainText().replace("\u200b", "").replace("\xa0", " ")


def links(rotulo) -> list[str]:
    return re.findall(r'<a [^>]*href="([^"]*)"', rotulo.text())


def test_bloco_de_codigo_preserva_espacos_em_monoespacada(app):
    rotulo = balao(Historico(), RESPOSTA)
    assert "<pre" in rotulo.text() and "monospace" in rotulo.text() and "background-color" in rotulo.text()
    assert CODIGO.expandtabs(4) in visivel(rotulo)
    assert "```" not in visivel(rotulo) and "Copiar código" in visivel(rotulo)


def test_copiar_leva_o_codigo_original_de_cada_bloco(app):
    historico = Historico()
    abertos = []
    historico.anchorClicked.connect(abertos.append)
    longo = "a" * 100
    rotulo = balao(historico, f"```\n{CODIGO}\n```\ne\n```js\n{longo}\n```")
    primeiro, segundo = links(rotulo)
    rotulo.linkActivated.emit(segundo)
    assert QGuiApplication.clipboard().text() == longo
    rotulo.linkActivated.emit(primeiro)
    assert QGuiApplication.clipboard().text() == CODIGO
    assert abertos == []


def test_cerca_recuada_e_sem_fechamento(app):
    historico = Historico()
    rotulo = balao(historico, "1. rode:\n   ```sh\n   ls\n     -la\n   ```")
    rotulo.linkActivated.emit(links(rotulo)[0])
    assert QGuiApplication.clipboard().text() == "ls\n  -la"
    rotulo = balao(historico, "```py\r\nx = 1\r\ny = 2")
    rotulo.linkActivated.emit(links(rotulo)[0])
    assert QGuiApplication.clipboard().text() == "x = 1\ny = 2"


def test_negrito_codigo_titulos_e_listas(app):
    rotulo = balao(Historico(), "# Um\n## Dois\n### Três\n**forte com `a**b`**\n- item\n  * sub\n2. outro")
    texto = visivel(rotulo)
    assert texto.split("\n") == ["Um", "Dois", "Três", "forte com a**b", "• item", "    • sub", "2. outro"]
    assert "<b>forte com <span" in rotulo.text() and "x-large" in rotulo.text() and "monospace" in rotulo.text()


def test_asteriscos_soltos_e_palavra_enorme_em_negrito(app):
    rotulo = balao(Historico(), f"2 ** 3 ** 4\n**{'z' * 80}**")
    assert visivel(rotulo) == f"2 ** 3 ** 4\n{'z' * 80}"


def test_html_e_links_do_modelo_nao_viram_marcacao(app):
    ruim = '<a href="https://mal.com">x</a> <img src="y.png"> [clique](https://mal.com)'
    texto = f"{ruim}\n# {ruim}\n- **{ruim}**\n`{ruim}`\n```\"><a href=x>\n{ruim}\n```"
    rotulo = balao(Historico(), texto)
    assert "<img" not in rotulo.text() and all(h.startswith("copiar:") for h in links(rotulo))
    assert visivel(rotulo).count(ruim) == 5


def test_links_das_fontes_e_texto_puro(app):
    historico = Historico()
    abertos = []
    historico.anchorClicked.connect(abertos.append)
    rotulo = balao(historico, "**oi**", links=[Item("Fonte", "https://ex.com/a", "22/12/2026", "")])
    assert links(rotulo) == ["https://ex.com/a"]
    rotulo.linkActivated.emit("https://ex.com/a")
    assert abertos == [QUrl("https://ex.com/a")]
    assert historico.toPlainText() == "Simão: **oi** Fonte 22/12/2026"


def test_balao_do_usuario_sai_como_foi_escrito(app):
    historico = Historico()
    texto = "# a **b** `c`\n```\nd\n```"
    rotulo = balao(historico, texto, do_usuario=True)
    assert visivel(rotulo) == texto and links(rotulo) == []
    assert historico.toPlainText() == f"Simão: {texto}"


def test_codigo_longo_nao_alarga_a_janela(app):
    historico = Historico()
    historico.resize(420, 500)
    historico.show()
    linhas = ["x" * 400, "soma = " + " + ".join(["valor"] * 80), "a.b(" * 90]
    rotulo = balao(historico, "```\n" + "\n".join(linhas) + "\n```\n`" + "y" * 300 + "`")
    for _ in range(5):
        app.processEvents()
    assert historico.widget().width() <= historico.viewport().width()
    assert rotulo.geometry().right() < historico.viewport().width()
    historico.close()


def test_imagem_aparece_no_balao_com_opcao_de_salvar(app, tmp_path, monkeypatch):
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QPushButton

    from simao.ui import historico as modulo

    imagem = QImage(900, 600, QImage.Format_RGB32)
    imagem.fill(0)
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    imagem.save(buffer, "JPEG")
    dados = bytes(buffer.data())
    destino = tmp_path / "gato.jpg"
    monkeypatch.setattr(modulo.QFileDialog, "getSaveFileName", lambda *a: (str(destino), ""))
    h = modulo.Historico()
    h.acrescentar_imagem("Simão", dados)
    assert any(r.pixmap().width() == 420 for r in h.widget().findChildren(QLabel) if not r.pixmap().isNull())
    assert not destino.exists()
    h.widget().findChildren(QPushButton)[-1].click()
    assert destino.read_bytes() == dados and "[imagem]" in h.toPlainText()
